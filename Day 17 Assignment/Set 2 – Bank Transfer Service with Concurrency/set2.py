import pyodbc
import threading
import time
import queue
from concurrent.futures import ThreadPoolExecutor, ProcessPoolExecutor
from contextlib import contextmanager
from multiprocessing import freeze_support

CONNECTION_STRING = (r'DRIVER={ODBC Driver 18 for SQL Server};'
                     r'SERVER=.\SQLEXPRESS;DATABASE=BankTransferDB;'
                     r'Trusted_Connection=yes;TrustServerCertificate=yes;')

@contextmanager
def get_connection(autocommit=False):
    connection = pyodbc.connect(CONNECTION_STRING, autocommit=autocommit)
    try:
        yield connection
        if not autocommit:
            connection.commit()
    except Exception:
        if not autocommit:
            connection.rollback()
        raise
    finally:
        connection.close()

balance = 10000
balance_lock = threading.Lock()

def unsafe_withdraw():
    global balance
    for _ in range(1000):
        current = balance
        time.sleep(0.00001)
        balance = current - 1

def safe_withdraw():
    global balance
    for _ in range(1000):
        with balance_lock:
            balance -= 1

def task1():
    global balance
    print('\nTASK 1: RACE CONDITION')
    for function in (unsafe_withdraw, safe_withdraw):
        balance = 10000
        threads = [threading.Thread(target=function) for _ in range(10)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()
        print('Balance without lock:' if function == unsafe_withdraw else 'Balance with lock:', balance)

def io_task(value):
    time.sleep(0.05)
    return value

def cpu_task(number):
    return sum(i * i for i in range(number))

def measure_execution(executor_class, function, count, workers):
    start = time.perf_counter()
    values = [1000000] * count if function == cpu_task else range(count)
    with executor_class(max_workers=workers) as executor:
        list(executor.map(function, values))
    return round(time.perf_counter() - start, 4)

def task2():
    print('\nTASK 2: THREADS VS PROCESSES')
    for label, function in [('I/O', io_task), ('CPU', cpu_task)]:
        for name, executor in [('Threads', ThreadPoolExecutor), ('Processes', ProcessPoolExecutor)]:
            print(label, name, measure_execution(executor, function, 10, 5), 'seconds')

class TransferService:
    def transfer(self, from_account, to_account, amount):
        if amount <= 0:
            raise ValueError('Transfer amount must be positive')
        with get_connection() as connection:
            cursor = connection.cursor()
            cursor.execute('UPDATE BankAccounts SET balance=balance-? WHERE account_id=? AND balance>=?', amount, from_account, amount)
            if cursor.rowcount != 1:
                raise ValueError('Insufficient balance or source account not found')
            cursor.execute('UPDATE BankAccounts SET balance=balance+? WHERE account_id=?', amount, to_account)
            if cursor.rowcount != 1:
                raise ValueError('Destination account not found')
            cursor.execute('INSERT INTO TransferHistory(from_account,to_account,amount) VALUES (?,?,?)', from_account, to_account, amount)
        print(f'Transfer successful: {amount} from {from_account} to {to_account}')

    def transfer_using_procedure(self, from_account, to_account, amount):
        try:
            with get_connection(autocommit=True) as connection:
                cursor = connection.cursor()
                cursor.execute('''SET NOCOUNT ON;
                    DECLARE @status VARCHAR(30);
                    EXEC dbo.usp_BankTransfer @from_account=?, @to_account=?, @amount=?, @status=@status OUTPUT;
                    SELECT @status;''', from_account, to_account, amount)
                while cursor.description is None:
                    if not cursor.nextset():
                        print('Stored procedure status: UNKNOWN')
                        return
                result = cursor.fetchone()
                print('Stored procedure status:', result[0] if result else 'UNKNOWN')
        except (pyodbc.Error, ValueError) as error:
            print('Stored procedure transfer failed:', error)

    def show_accounts(self):
        with get_connection() as connection:
            for row in connection.cursor().execute('SELECT account_id, account_holder, balance FROM BankAccounts'):
                print(row)

# The PDF output shows account IDs 101, 102 and 103.
def producer(request_queue):
    requests = [(101,102,100), (102,103,200), (101,103,150), (103,102,50), (102,101,100)]
    for request in requests:
        request_queue.put(request)
        print('Request added:', request)

def worker(request_queue, service):
    while True:
        request = request_queue.get()
        try:
            if request is None:
                break
            try:
                service.transfer(*request)
            except (pyodbc.Error, ValueError) as error:
                print('Queue transfer failed:', error)
        finally:
            request_queue.task_done()

def task5(service):
    print('\nTASK 5: QUEUE PRODUCER AND WORKER')
    request_queue = queue.Queue()
    worker_thread = threading.Thread(target=worker, args=(request_queue, service))
    producer_thread = threading.Thread(target=producer, args=(request_queue,))
    worker_thread.start()
    producer_thread.start()
    producer_thread.join()
    request_queue.join()
    request_queue.put(None)
    worker_thread.join()
    print('All queued requests processed.')

def main():
    task1()
    task2()
    service = TransferService()
    print('\nTASK 3: DATABASE TRANSACTION')
    try:
        service.transfer(101, 102, 500)
    except (pyodbc.Error, ValueError) as error:
        print('Transfer failed and transaction rolled back:', error)
    print('\nAccount balances after Task 3:')
    service.show_accounts()
    print('\nTASK 4: STORED PROCEDURE')
    service.transfer_using_procedure(101, 102, 300)
    task5(service)
    print('\nFINAL ACCOUNT BALANCES')
    service.show_accounts()

if __name__ == '__main__':
    freeze_support()
    main()
