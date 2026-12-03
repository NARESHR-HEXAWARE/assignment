from dataclasses import dataclass
from decimal import Decimal
from typing import Final, Protocol
from io import StringIO
from timeit import repeat
import argparse

TAX_RATE: Final[Decimal] = Decimal('0.18')
# To demonstrate the static error, uncomment the next line and run mypy.
# TAX_RATE = Decimal('0.20')  # Cannot assign to final name "TAX_RATE"

@dataclass(frozen=True)
class InvoiceLine:
    name: str
    quantity: int
    price: Decimal
    @property
    def total(self):
        return self.quantity * self.price
    def __str__(self):
        return f'{self.name:<24}{self.quantity:>6}{self.price:>14,.2f}{self.total:>16,.2f}\n'
    def __repr__(self):
        return f'InvoiceLine({self.name!r}, {self.quantity!r}, {self.price!r})'

class Printable(Protocol):
    def render(self) -> str: ...

class Invoice:
    def __init__(self, number, lines):
        self.number, self.lines = number, lines
    def __repr__(self):
        return f'Invoice(number={self.number!r}, lines={len(self.lines)})'
    def __str__(self):
        subtotal = sum((line.total for line in self.lines), Decimal('0'))
        tax = (subtotal * TAX_RATE).quantize(Decimal('0.01'))
        rows = ''.join(map(str, self.lines))
        header = f'{"Item":<24}{"Qty":>6}{"Price (INR)":>14}{"Total (INR)":>16}'
        return f'''INVOICE {self.number}
{header}
{'-'*60}
{rows}{'-'*60}
Subtotal: ₹{subtotal:,.2f}
Tax (18%): ₹{tax:,.2f}
Total: ₹{subtotal+tax:,.2f}'''
    def render(self):
        return str(self)

class Receipt:
    def render(self):
        return 'Receipt: Payment received.'

def print_document(document: Printable):
    print(document.render())

def concatenate(rows):
    result = ''
    for row in rows:
        result += row
    return result

def join_rows(rows):
    return ''.join(rows)

def string_io(rows):
    buffer = StringIO()
    for row in rows:
        buffer.write(row)
    return buffer.getvalue()

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--full', action='store_true')
    args = parser.parse_args()
    lines = [InvoiceLine(f'Product {i+1}', 2, Decimal('1250.50')) for i in range(1000)]
    rows = list(map(str, lines))
    assert concatenate(rows) == join_rows(rows) == string_io(rows)
    print('Timing table: best of 5 repeats, milliseconds per 1000-item build')
    for method in [concatenate, join_rows, string_io]:
        elapsed = min(repeat(lambda: method(rows), number=100, repeat=5)) / 100
        print(f'{method.__name__:15} {elapsed*1000:10.4f}')
    print_document(Invoice('INV001', lines if args.full else lines[:3]))
    print_document(Receipt())
    print(repr(lines[0]), repr(Invoice('INV001', lines)))
    print('__str__ is used by print/str; __repr__ by repr and container displays.')
    print('Final is enforced by static type checkers, not Python runtime.')
