import csv
from collections import Counter
from contextlib import contextmanager
from decimal import Decimal, InvalidOperation
from pathlib import Path
BASE = Path(__file__).resolve().parent
class PaymentError(Exception): pass
class ValidationError(PaymentError): pass
class ReconciliationError(PaymentError): pass
class InvalidAmountError(ValidationError): pass
@contextmanager
def audit_log(path):
    with path.open('w', encoding='utf-8') as log:
        yield log

def validate(row):
    try:
        amount = Decimal(row['amount'])
    except InvalidOperation as exc:
        raise InvalidAmountError('Invalid numeric amount') from exc
    if not amount.is_finite() or amount <= 0:
        raise InvalidAmountError('Amount must be positive and finite')
    mode = row['mode']
    if not mode:
        raise KeyError('Missing payment mode')
    if mode not in {'UPI','Card','Cash'}:
        raise ValueError('Unsupported payment mode')
    if row['id'] == '':
        raise ValidationError('Missing payment ID')
    return {'id': row['id'], 'amount': amount, 'mode': mode}

def generate_sample(path):
    with path.open('w', newline='') as f:
        w = csv.writer(f); w.writerow(['id','amount','mode'])
        for i in range(1,201):
            w.writerow([i, 'bad' if i%20==0 else -10 if i%19==0 else i*10, '' if i%17==0 else 'Unknown' if i%13==0 else ['UPI','Card','Cash'][i%3]])

def ingest(path):
    valid, failures, seen = [], [], set()
    with audit_log(BASE/'audit.log') as log, path.open(newline='') as f:
        for line,row in enumerate(csv.DictReader(f),2):
            try:
                payment = validate(row)
                if payment['id'] in seen:
                    raise ReconciliationError('Duplicate ID')
            except (InvalidAmountError, ValidationError, ReconciliationError, PaymentError, ValueError, KeyError) as exc:
                failures.append((line,type(exc).__name__,str(exc)))
                print(f'{line}: {type(exc).__name__}: {exc}',file=log)
            else:
                valid.append(payment); seen.add(payment['id'])
            finally:
                print(f'Processed line {line}',file=log)
    with (BASE/'valid_payments.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=['id','amount','mode']); w.writeheader(); w.writerows(valid)
    with (BASE/'payment_errors.csv').open('w',newline='') as f:
        w=csv.writer(f); w.writerow(['line','error','message']); w.writerows(failures)
    counts=Counter(kind for _,kind,_ in failures)
    totals={mode:sum(p['amount'] for p in valid if p['mode']==mode) for mode in sorted({p['mode'] for p in valid})}
    report=f'Valid: {len(valid)}; Failed: {len(failures)}\nFailures: {dict(counts)}\nTotals: {totals}'
    (BASE/'payment_summary.txt').write_text(report); print(report)
    return valid,failures
# Before: bare except: pass hides errors and catches interrupts.
# After: catch only expected exceptions and record the reason, as above.
if __name__=='__main__':
    path=BASE/'payments.csv'
    if not path.exists(): generate_sample(path)
    valid, failures=ingest(path)
    assert len(valid)+len(failures)==200
