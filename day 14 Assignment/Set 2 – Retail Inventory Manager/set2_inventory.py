from dataclasses import dataclass
from functools import total_ordering
from collections import deque
from typing import Generic, TypeVar

T = TypeVar('T')
class Repository(Generic[T]):
    def __init__(self):
        self.items: dict[str,T] = {}
    def add(self, key: str, value: T):
        if key in self.items:
            raise ValueError('Duplicate key')
        self.items[key] = value
    def get(self, key: str) -> T:
        return self.items[key]
    def remove(self, key: str) -> T:
        return self.items.pop(key)

@total_ordering
@dataclass(eq=False)
class Product:
    sku: str
    name: str
    category: str
    stock: int
    def key(self):
        return self.category, -self.stock, self.name, self.sku
    def __eq__(self, other):
        if not isinstance(other, Product): return NotImplemented
        return self.key() == other.key()
    def __lt__(self, other):
        if not isinstance(other, Product): return NotImplemented
        return self.key() < other.key()

@dataclass
class Supplier:
    name: str
    contact: str

class Inventory:
    def __init__(self):
        self.repository = Repository[Product]()
        self.products = self.repository.items
        self.activity = deque(maxlen=10)
    def add(self, product):
        if product.stock < 0: raise ValueError('Negative stock')
        self.repository.add(product.sku, product)
        self.activity.append(f'Added {product.sku}: {product.stock}')
    def update(self, sku, quantity):
        if quantity < 0: raise ValueError('Negative stock')
        p = self.repository.get(sku)
        self.activity.append(f'{sku}: {p.stock} -> {quantity}')
        p.stock = quantity
    def remove(self, sku):
        self.repository.remove(sku)
        self.activity.append(f'Removed {sku}')
    def low_stock(self, threshold=5):
        return [p for p in self.products.values() if p.stock < threshold]

def main():
    inventory = Inventory()
    for p in [Product('S1','Mouse','Electronics',20), Product('S2','Keyboard','Electronics',3), Product('S3','Pen','Stationery',4), Product('S4','Notebook','Stationery',12)]:
        inventory.add(p)
    for quantity in range(21,32):
        inventory.update('S1',quantity)
    inventory.remove('S4')
    print('Lookup:', inventory.repository.get('S1'))
    print('Low stock:', inventory.low_stock())
    ordered = sorted(inventory.products.values(), key=lambda p: (p.category,-p.stock,p.name,p.sku))
    assert ordered == sorted(inventory.products.values())
    print('Sorted products:', *ordered, sep='\n')
    print('Comparison:', ordered[0] <= ordered[1])
    print('Last ten activities:', *inventory.activity, sep='\n')
    suppliers = Repository[Supplier]()
    suppliers.add('V1', Supplier('ABC Supplies','sales@example.com'))
    print('Supplier:', suppliers.get('V1'))
    a,b = int('100'),int('100')
    c,d = int('1000'),int('1000')
    print('Small integers: ==', a==b, 'is', a is b)
    print('Large integers: ==', c==d, 'is', c is d)
    print('Caching is implementation dependent; use == for numeric equality.')

if __name__ == '__main__':
    main()
