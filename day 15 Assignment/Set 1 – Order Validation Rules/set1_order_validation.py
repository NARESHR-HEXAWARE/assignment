from dataclasses import dataclass
from datetime import date, timedelta
from functools import reduce, partial
import re

@dataclass
class Order:
    id: int
    amount: float
    pincode: str
    stock: int
    coupon_expiry: date | None
    payment: str

today = date.today()
positive = lambda o: o.amount > 0
valid_pin = lambda o: bool(re.fullmatch(r'[1-9][0-9]{5}', o.pincode))
in_stock = lambda o: o.stock > 0
valid_coupon = lambda o: o.coupon_expiry is None or o.coupon_expiry >= today
valid_payment = lambda o: o.payment in {'UPI', 'CARD', 'COD'}

def and_(*rules):
    return lambda o: all(rule(o) for rule in rules)

def or_(*rules):
    return lambda o: any(rule(o) for rule in rules)

def negate(rule):
    return lambda o: not rule(o)

def tax(amount, rate):
    return round(amount * (1 + rate), 2)

# Illustrative rates, not statutory tax rates.
calculators = {state: partial(tax, rate=rate) for state, rate in
               [('Tamil Nadu', .05), ('Kerala', .08), ('Karnataka', .10)]}

# Before: missing order silently returns None.
def old_find(orders, order_id):
    for order in orders:
        if order.id == order_id:
            return order

# After: explicit optional return and guard at caller.
def find_order_by_id(orders, order_id) -> Order | None:
    return next((o for o in orders if o.id == order_id), None)

def show_order(orders, order_id):
    if (order := find_order_by_id(orders, order_id)) is None:
        print(f'Order {order_id} not found')
        return
    print(order)

if __name__ == '__main__':
    future = today + timedelta(days=5)
    past = today - timedelta(days=1)
    orders = [Order(i, a, p, s, c, m) for i, (a,p,s,c,m) in enumerate([
        (100,'600001',2,future,'UPI'), (200,'600002',1,None,'CARD'),
        (0,'600001',1,None,'UPI'), (300,'123',2,None,'COD'),
        (400,'600001',0,None,'UPI'), (500,'600001',2,past,'CARD'),
        (600,'600001',1,None,'CHEQUE'), (700,'600001',1,today,'COD'),
        (800,'600001',3,None,'CARD'), (900,'600001',4,future,'UPI')],1)]
    rule = and_(positive, valid_pin, in_stock, valid_coupon, valid_payment)
    accepted = list(filter(rule, orders))
    rejected = list(filter(negate(rule), orders))
    amounts = list(map(lambda o: o.amount, accepted))
    total = reduce(lambda a,b: a+b, amounts, 0)
    highest = reduce(max, amounts, 0)
    print('Accepted:', [o.id for o in accepted], 'Rejected:', [o.id for o in rejected])
    print('Total payable before tax:', total, 'Highest:', highest)
    print('Stock or valid payment:', [o.id for o in filter(or_(in_stock, valid_payment), orders)])
    for state, calc in calculators.items():
        print(state, calc(total))
    show_order(orders, 1)
    show_order(orders, 99)
    assert len(accepted) == 5 and total == 2700 and highest == 900
    assert find_order_by_id(orders, 99) is None
    assert calculators['Tamil Nadu'](100) == 105
    print('All tests passed')
