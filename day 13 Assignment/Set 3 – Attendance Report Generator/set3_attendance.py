from dataclasses import dataclass, field, FrozenInstanceError
from datetime import date
import re

@dataclass(frozen=True, eq=False)
class Learner:
    learner_id: str
    name: str
    def __post_init__(self):
        if not self.validate_id(self.learner_id):
            raise ValueError('Invalid learner ID')
    def __eq__(self, other):
        if not isinstance(other, Learner):
            return NotImplemented
        return self.learner_id == other.learner_id
    def __hash__(self):
        return hash(self.learner_id)
    @staticmethod
    def validate_id(value):
        return bool(re.fullmatch(r'L[0-9]{3}', value))
    @classmethod
    def from_dict(cls, data):
        return cls(data['learner_id'].strip().upper(), data['name'].strip())

@dataclass(frozen=True, eq=False)
class Course:
    course_id: str
    title: str
    def __eq__(self, other):
        if not isinstance(other, Course):
            return NotImplemented
        return self.course_id == other.course_id
    def __hash__(self):
        return hash(self.course_id)

@dataclass(frozen=True)
class AttendanceRecord:
    learner: Learner
    day: date
    status: str

def parse_line(line):
    parts = [part.strip() for part in line.strip().split('|')]
    if len(parts) != 4:
        raise ValueError('Expected four fields')
    learner_id, name, day, status = parts
    learner_id, status = learner_id.upper(), status.upper()
    if not Learner.validate_id(learner_id) or not name or status not in ('P', 'A'):
        raise ValueError('Invalid ID, name or status')
    if not re.fullmatch(r'[0-9]{4}-[0-9]{2}-[0-9]{2}', day):
        raise ValueError('Expected YYYY-MM-DD')
    return AttendanceRecord(Learner(learner_id, name), date.fromisoformat(day), status)

def report(records):
    totals = {}
    seen = set()
    for record in records:
        key = (record.learner, record.day)
        if key in seen:
            print('Duplicate learner/date skipped:', key)
            continue
        seen.add(key)
        counts = totals.setdefault(record.learner, [0, 0])
        counts[0] += record.status == 'P'
        counts[1] += 1
    print('BATCH ATTENDANCE REPORT'.center(56))
    print('ID'.ljust(9) + 'Name'.ljust(20) + 'Present'.rjust(9) + 'Total'.rjust(8) + 'Rate'.rjust(10))
    print('-'*56)
    for learner, (present, total) in sorted(totals.items(), key=lambda item: item[0].learner_id):
        print(learner.learner_id.ljust(9) + learner.name[:20].ljust(20) + str(present).rjust(9) + str(total).rjust(8) + '{:.1%}'.format(present/total).rjust(10))

if __name__ == '__main__':
    learner = Learner.from_dict({'learner_id':'L101', 'name':'Asha'})
    course = Course('PY13', 'Python')
    print('Learner dictionary:', {learner:'Enrolled'}[Learner('L101','Asha')])
    print('Course dictionary:', {course:'Active'}[Course('PY13','Python')])
    lines = ['L101|Asha|2024-03-01|P', 'L101|Asha|2024-03-02|A', 'L102|Ravi|2024-03-01|P', 'L102|Ravi|2024-03-02|P', 'bad|line', 'L103|Meera|2024-02-30|P']
    records = []
    for line in lines:
        try:
            records.append(parse_line(line))
        except ValueError as exc:
            print('Malformed:', line, '-', exc)
    report(records)
    try:
        records[0].status = 'A'
    except FrozenInstanceError as exc:
        print('Immutable record:', exc)
    text = ' asha '
    print('Original:', repr(text), 'New:', repr(text.strip().title()))
    print('Strings are immutable. __eq__ compares identity fields; __hash__ enables dictionary lookup.')
