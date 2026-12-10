from dataclasses import dataclass
from functools import reduce

@dataclass
class DiscountRule:
    name: str
    rate: float
    def __call__(self, fee):
        return round(fee * (1 - self.rate), 2)

# Example rates; apply sequentially to remaining fee.
rules = [DiscountRule('Early bird', .10), DiscountRule('Sibling', .05), DiscountRule('Scholarship', .20)]

def chain(fee, rules):
    return reduce(lambda amount, rule: rule(amount), rules, fee)

# Illustrative procedural original (not supplied in assignment).
def original(fees):
    result = []
    for fee in fees:
        if fee > 0:
            result.append(round(fee * .90, 2))
    return result

refactored = lambda fees: [round(fee * .90, 2) for fee in fees if fee > 0]

@dataclass
class Student:
    name: str
    fee: float
    def get_fee(self):
        return self.fee
    def label(self):
        return self.name.upper()

if __name__ == '__main__':
    trace = []
    def apply(amount, rule):
        result = rule(amount)
        trace.append(rule.name)
        print(rule.name, amount, '->', result)
        return result
    final = reduce(apply, rules, 10000)
    assert trace == ['Early bird', 'Sibling', 'Scholarship']
    assert final == chain(10000, rules) == 6840
    fees = [1000, 0, -5, 2000]
    assert original(fees) == refactored(fees)
    print('Original / refactored:', original(fees), refactored(fees))
    # Constructor reference passed directly to map.
    students = list(map(Student, ['Anu','Ravi'], [5000,3000]))
    print(sorted(students, key=Student.get_fee))
    # Bound methods carry their instance; invoke via callable references.
    methods = [s.get_fee for s in students]
    print(list(map(lambda method: method(), sorted(methods, key=lambda method: method()))))
    dispatch = {'label': students[0].label, 'fee': students[0].get_fee, 'new': Student}
    print(dispatch['label'](), dispatch['fee'](), dispatch['new']('Meena', 4000))
    bad = [lambda x: x * i for i in range(3)]
    fixed = [lambda x, i=i: x * i for i in range(3)]
    # Late binding: all bad lambdas read the final loop value; defaults capture each value.
    print('Late binding:', [f(10) for f in bad], 'Fixed:', [f(10) for f in fixed])
    assert [f(10) for f in bad] == [20,20,20]
    assert [f(10) for f in fixed] == [0,10,20]
    print('All tests passed')
