from dataclasses import dataclass
from datetime import datetime, date, timedelta, timezone
from zoneinfo import ZoneInfo

UTC = timezone.utc
IST = ZoneInfo('Asia/Kolkata')
NY = ZoneInfo('America/New_York')

@dataclass
class Invoice:
    id: int
    issued: datetime
    amount: float
    @property
    def due_date(self):
        return self.issued.date() + timedelta(days=30)
    def overdue_days(self, now):
        if now.utcoffset() is None or self.issued.utcoffset() is None:
            raise ValueError('Aware datetimes required')
        return max(0, (now.astimezone(self.issued.tzinfo).date() - self.due_date).days)

def convert(timestamp, zone):
    if timestamp.utcoffset() is None:
        raise ValueError('Naive datetime has no time-zone information')
    return timestamp.astimezone(zone)

def next_working_day(day, holidays):
    day += timedelta(days=1)
    while day.weekday() >= 5 or day in holidays:
        day += timedelta(days=1)
    return day

def find_invoice(invoices, invoice_id) -> Invoice | None:
    return next((i for i in invoices if i.id == invoice_id), None)

def display_invoice(invoices, invoice_id):
    invoice = find_invoice(invoices, invoice_id)
    if invoice is None:
        print('Invoice not found:', invoice_id)
        return
    print(invoice.id, invoice.due_date)

if __name__ == '__main__':
    stamp = datetime(2026, 1, 1, 23, 0, tzinfo=UTC)
    for zone in (UTC, IST, NY):
        print(zone, convert(stamp, zone))
    assert convert(stamp, IST).day == 2
    assert convert(stamp, NY).hour == 18
    summer = datetime(2026, 7, 1, 12, tzinfo=UTC)
    assert convert(summer, NY).hour == 8
    print('New York summer:', convert(summer, NY))
    invoice = Invoice(1, stamp, 1000)
    assert invoice.due_date == date(2026, 1, 31)
    assert invoice.overdue_days(datetime(2026,1,31,tzinfo=UTC)) == 0
    assert invoice.overdue_days(datetime(2026,2,1,tzinfo=UTC)) == 1
    assert invoice.overdue_days(stamp) == 0
    print('Due date:', invoice.due_date, 'Due day: 0; next day: 1 overdue')
    holiday = {date(2026, 2, 2)}
    assert next_working_day(date(2026,1,30), holiday) == date(2026,2,3)
    print('Next working day:', next_working_day(date(2026,1,30), holiday))
    # Naive datetimes lack zone information; aware datetimes identify an instant.
    try:
        convert(datetime(2026,1,1), IST)
    except ValueError as exc:
        print(exc)
    else:
        raise AssertionError('Naive timestamp should fail')
    invoices = [invoice, Invoice(2, stamp, 2000), Invoice(3, stamp-timedelta(days=2), 500)]
    now = datetime(2026,2,5,tzinfo=UTC)
    overdue = sorted(filter(lambda i: i.overdue_days(now)>0, invoices), key=lambda i: (i.overdue_days(now), i.amount), reverse=True)
    assert [i.id for i in overdue] == [3,2,1]
    print('Overdue:', [(i.id, i.overdue_days(now), i.amount) for i in overdue])
    display_invoice(invoices, 99)
    print('All tests passed')
