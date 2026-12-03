from dataclasses import dataclass
from functools import total_ordering
from itertools import islice
from collections import defaultdict
import heapq

@total_ordering
@dataclass(frozen=True, eq=False)
class Learner:
    learner_id: str
    name: str
    course: str
    score: int
    seniority: int
    registered: int
    completed: frozenset[str]
    def key(self):
        return self.course, -self.score, self.name, self.learner_id
    def __eq__(self, other):
        if not isinstance(other, Learner): return NotImplemented
        return self.key() == other.key()
    def __lt__(self, other):
        if not isinstance(other, Learner): return NotImplemented
        return self.key() < other.key()

MANDATORY = frozenset({'Python Basics','Logic'})
def eligible(learner):
    return MANDATORY <= learner.completed

def batches(learners, size):
    if size <= 0: raise ValueError('Batch size must be positive')
    iterator = iter(learners)
    while True:
        batch = list(islice(iterator,size))
        if not batch: return
        yield batch

def main():
    data = [Learner('L1','Asha','Python',88,2,1,MANDATORY), Learner('L2','Ravi','Python',94,3,2,MANDATORY), Learner('L3','Meena','Python',91,3,3,MANDATORY), Learner('L4','Arun','Python',95,4,4,frozenset({'Logic'})), Learner('L5','Divya','Data',92,1,5,MANDATORY), Learner('L6','Kiran','Data',89,2,6,MANDATORY), Learner('L1','Asha','Python',88,2,7,MANDATORY)]
    print('Sample registrations:', *data, sep='\n')
    seen, unique = set(), []
    for learner in sorted(data,key=lambda l:l.registered):
        key = learner.learner_id, learner.course
        if key not in seen:
            seen.add(key)
            unique.append(learner)
    print('Duplicates removed:', len(data)-len(unique))
    queues = defaultdict(list)
    for learner in unique:
        print(learner.name, 'eligible:', eligible(learner), 'missing:', sorted(MANDATORY-learner.completed))
        if eligible(learner):
            heapq.heappush(queues[learner.course],(-learner.seniority,learner.registered,learner.learner_id,learner))
    capacities = {'Python':2,'Data':1}
    roster = []
    for course, queue in queues.items():
        for _ in range(min(capacities[course],len(queue))):
            learner = heapq.heappop(queue)[-1]
            roster.append(learner)
            print('Promoted:', course, learner.name)
        print('Remaining waitlist:', course, [entry[-1].name for entry in sorted(queue)])
    ordered = sorted(roster,key=lambda l:(l.course,-l.score,l.name,l.learner_id))
    assert ordered == sorted(roster)
    print('Final roster:', *ordered, sep='\n')
    for number,batch in enumerate(batches(ordered,2),1):
        print('Batch',number,[l.name for l in batch])

if __name__ == '__main__':
    main()
