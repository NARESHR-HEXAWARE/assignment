import pyodbc
from contextlib import contextmanager
from concurrent.futures import ThreadPoolExecutor, as_completed

CONNECTION_STRING = (r'DRIVER={ODBC Driver 18 for SQL Server};'
                     r'SERVER=.\SQLEXPRESS;DATABASE=OrderServiceDB;'
                     r'Trusted_Connection=yes;TrustServerCertificate=yes;')

@contextmanager
def get_connection():
    connection = pyodbc.connect(CONNECTION_STRING, autocommit=False)
    try:
        yield connection
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()

class OrderDAO:
    def create(self, customer_name, product_id, quantity):
        with get_connection() as connection:
            cursor = connection.cursor()
            cursor.execute('''SET NOCOUNT ON;
                INSERT INTO Orders(customer_name, product_id, quantity, total_amount, order_status)
                SELECT ?, product_id, ?, ? * price, 'PLACED'
                FROM Products WHERE product_id = ?;
                SELECT CAST(SCOPE_IDENTITY() AS INT);''',
                customer_name, quantity, quantity, product_id)
            result = cursor.fetchone()[0]
            if result is None:
                raise ValueError('Product not found')
            return result

    def get_by_id(self, order_id):
        with get_connection() as connection:
            return connection.cursor().execute('SELECT * FROM Orders WHERE order_id=?', order_id).fetchone()

    def update_status(self, order_id, status):
        with get_connection() as connection:
            return connection.cursor().execute('UPDATE Orders SET order_status=? WHERE order_id=?', status, order_id).rowcount

    def delete(self, order_id):
        with get_connection() as connection:
            return connection.cursor().execute('DELETE FROM Orders WHERE order_id=?', order_id).rowcount

    def list(self):
        with get_connection() as connection:
            return connection.cursor().execute('SELECT * FROM Orders ORDER BY order_id').fetchall()

    def place_order(self, customer_name, product_id, quantity):
        with get_connection() as connection:
            cursor = connection.cursor()
            cursor.execute('{CALL dbo.usp_PlaceOrder (?,?,?)}', customer_name, product_id, quantity)
            while cursor.description is None:
                if not cursor.nextset():
                    return None
            result = cursor.fetchone()
            return result[0] if result else None

    def get_order_summary(self, fetch_mode):
        with get_connection() as connection:
            cursor = connection.cursor().execute('SELECT * FROM dbo.vw_order_summary ORDER BY order_id')
            if fetch_mode == 'one':
                return cursor.fetchone()
            if fetch_mode == 'many':
                return cursor.fetchmany(5)
            if fetch_mode == 'all':
                return cursor.fetchall()
            raise ValueError('Invalid fetch mode')

def place_concurrent_order(number):
    try:
        order_id = OrderDAO().place_order(f'Customer{number}', 103, 1)
        return f'Thread {number}: Order {order_id} created'
    except Exception as error:
        return f'Thread {number}: Failed - {error}'

def main():
    dao = OrderDAO()
    print('\nTASK 1: ORDER CRUD')
    try:
        order_id = dao.create('Arun', 102, 2)
        print('Created order:', order_id)
        print('Order details:', dao.get_by_id(order_id))
        print('Updated rows:', dao.update_status(order_id, 'SHIPPED'))
        print('All orders:', dao.list())
    except Exception as error:
        print('CRUD error:', error)
    print('\nTASK 2: STORED PROCEDURE')
    try:
        print('Stored procedure order created:', dao.place_order('Priya', 103, 2))
    except Exception as error:
        print('Order failed:', error)
    try:
        dao.place_order('TestCustomer', 102, 100000)
    except pyodbc.Error as error:
        print('Expected stock failure:', error)
        print('Transaction rolled back.')
    print('\nTASK 3: SQL INJECTION (local test database only)')
    malicious_input = "' OR 1=1 --"
    with get_connection() as connection:
        cursor = connection.cursor()
        unsafe_query = "SELECT * FROM Orders WHERE customer_name='" + malicious_input + "'"
        print('Unsafe query:', unsafe_query)
        cursor.execute(unsafe_query)
        print('Unsafe result count:', len(cursor.fetchall()))
        cursor.execute('SELECT * FROM Orders WHERE customer_name=?', malicious_input)
        print('Safe result:', cursor.fetchall())
    print('\nTASK 4: FETCH METHODS')
    for mode in ('one', 'many', 'all'):
        print('fetch' + mode + ':', dao.get_order_summary(mode))
    print('\nTASK 5: THREADPOOL EXECUTOR')
    with ThreadPoolExecutor(max_workers=5) as executor:
        futures = [executor.submit(place_concurrent_order, i) for i in range(1, 21)]
        for future in as_completed(futures):
            print(future.result())
    print('\nAll tasks completed.')

if __name__ == '__main__':
    main()
