from dataclasses import dataclass, FrozenInstanceError
from typing import NamedTuple, Protocol
import csv
import sys

class Customer:
    __slots__ = ('_email',)
    def __init__(self, email):
        email = email.strip().casefold()
        if not self.valid_email(email):
            raise ValueError('Invalid email')
        object.__setattr__(self, '_email', email)
    @property
    def email(self):
        return self._email
    def __setattr__(self, name, value):
        raise AttributeError('Customer is immutable')
    def __delattr__(self, name):
        raise AttributeError('Customer is immutable')
    def __eq__(self, other):
        if not isinstance(other, Customer):
            return NotImplemented
        return self.email == other.email
    def __hash__(self):
        return hash(self.email)
    def __repr__(self):
        return f'Customer({self.email!r})'
    def __str__(self):
        return self.email
    @staticmethod
    def valid_email(email):
        parts = email.split('@')
        return len(parts) == 2 and all(parts) and '.' in parts[1] and not any(c.isspace() for c in email)
    @classmethod
    def from_csv_line(cls, line):
        return cls(next(csv.reader([line]))[0])

@dataclass(frozen=True)
class FrozenCustomer:
    email: str
    def __post_init__(self):
        object.__setattr__(self, 'email', Customer(self.email).email)

class TupleCustomer(NamedTuple):
    email: str
    @classmethod
    def from_email(cls, email):
        return cls(Customer(email).email)

def clean_name(name):
    return ' '.join(name.strip().title().split())

def split_name(name):
    return tuple(clean_name(name).split(maxsplit=1))

def mask_phone(phone):
    digits = ''.join(c for c in phone if c.isdigit())
    return '*' * max(0, len(digits)-4) + digits[-4:]

class Notifier(Protocol):
    def send(self, message: str) -> None: ...

class EmailNotifier:
    def send(self, message: str) -> None:
        print('Email:', message)

class SmsNotifier:
    def send(self, message: str) -> None:
        print('SMS:', message)

def notify(notifier: Notifier, message: str):
    notifier.send(message)

if __name__ == '__main__':
    records = [Customer(' ASHA@example.com '), Customer.from_csv_line('asha@example.com,web'), Customer('ravi@example.com')]
    print('Before:', len(records), 'After:', len(set(records)))
    print(sorted(set(records), key=lambda c: c.email))
    print('Equal hashes:', hash(records[0]) == hash(records[1]))
    for obj in [records[0], FrozenCustomer(' ASHA@example.com '), TupleCustomer.from_email(' ASHA@example.com ')]:
        size = sys.getsizeof(obj) + (sys.getsizeof(obj.__dict__) if hasattr(obj, '__dict__') else 0)
        print(type(obj).__name__, str(obj), repr(obj), 'shallow bytes including instance dict:', size)
        try:
            obj.email = 'new@example.com'
        except AttributeError as exc:
            print('Immutable:', type(exc).__name__)
    print('NamedTuple raw constructor does not normalize; use from_email.')
    print('Clean:', clean_name('  aSHA   kumar '), split_name('  aSHA   kumar '), mask_phone('+91 9876543210'))
    original = '  ASHA  '
    cleaned = original.strip().casefold()
    print('Original:', repr(original), 'New:', repr(cleaned), id(original), id(cleaned))
    a = sys.intern(''.join(['customer', '_id']))
    b = sys.intern('customer_id')
    print('Interned IDs:', id(a), id(b), a is b)
    notify(EmailNotifier(), 'Customer verified')
    notify(SmsNotifier(), 'Customer verified')
    print('Equal objects must have equal hashes; immutable identity prevents broken set lookup.')
