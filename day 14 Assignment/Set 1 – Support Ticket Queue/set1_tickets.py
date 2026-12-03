from dataclasses import dataclass
from collections import Counter, defaultdict
from operator import attrgetter
import heapq

@dataclass(frozen=True)
class Ticket:
    number: int
    user: str
    summary: str
    category: str
    priority: int
    created: int
    resolved: bool

class UnresolvedIterator:
    def __init__(self, tickets):
        self.items = iter(tickets)
    def __iter__(self):
        return self
    def __next__(self):
        while True:
            ticket = next(self.items)
            if not ticket.resolved:
                return ticket

def unique_tickets(tickets):
    seen, result = set(), []
    for t in sorted(tickets, key=attrgetter('created', 'number')):
        key = (t.user, t.summary)
        if key not in seen:
            seen.add(key)
            result.append(t)
    return result

def main():
    categories = ['Network', 'Hardware', 'Software']
    tickets = [Ticket(i+1, f'User{i%6+1}', f'Issue {i%4+1}', categories[i%3], i%5+1, i, i%7==0) for i in range(30)]
    print('Original 30 tickets:', *tickets, sep='\n')
    unique = unique_tickets(tickets)
    print('\nDuplicates removed:', len(tickets)-len(unique))
    print('Retained:', *unique, sep='\n')
    ordered = sorted(unique, key=lambda t: (-t.priority, t.created, t.number))
    alternate = sorted(sorted(unique, key=attrgetter('created','number')), key=attrgetter('priority'), reverse=True)
    assert ordered == alternate
    print('\nSorted tickets:', *ordered, sep='\n')
    queue = [(-t.priority,t.created,t.number,t) for t in unique if not t.resolved]
    heapq.heapify(queue)
    print('\nWork queue:')
    while queue:
        print(heapq.heappop(queue)[-1])
    print('\nCategory counts:', dict(Counter(t.category for t in unique)))
    users = defaultdict(int)
    for t in unique:
        users[t.user] += 1
    print('User counts:', dict(users))
    print('\nUnresolved iterator:', *UnresolvedIterator(unique), sep='\n')

if __name__ == '__main__':
    main()
