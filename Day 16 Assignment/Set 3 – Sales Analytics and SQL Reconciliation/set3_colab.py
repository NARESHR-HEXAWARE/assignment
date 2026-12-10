from collections import Counter
from itertools import groupby
from statistics import mean
import sqlite3, csv
class DataQualityError(Exception): pass
# One row per order; sample values because Day 6 data was not supplied.
RAW=[(1,'A','Electronics','2026-01','South','Chennai',1200),(2,'B','Books','2026-01','South','Madurai',300),(3,'A','Books','2026-02','South','Chennai',400),(4,'C','Electronics','2026-02','North','Delhi',1500),(5,'B','Books','2026-02','North','Delhi',700),(6,'D','Books','2026-02','North','Delhi',None)]
def clean(rows):
    for r in rows:
        try:
            if r[-1] is None: raise DataQualityError(f'Order {r[0]} missing price')
        except DataQualityError as e: print(e)
        else: yield r

def grouped_sum(rows,index):
    return [(k,sum(r[-1] for r in g)) for k,g in groupby(sorted(rows,key=lambda r:r[index]),key=lambda r:r[index])]
def revenue_category(rows): return grouped_sum(rows,2)
def top_customers(rows,n=3): return sorted(grouped_sum(rows,1),key=lambda x:(-x[1],x[0]))[:n]
def partition(rows): return sorted([('high' if r[-1]>=1000 else 'low',r[0]) for r in rows])
def monthly(rows): return grouped_sum(rows,3)
def repeat_customers(rows): return sorted((k,v) for k,v in Counter(r[1] for r in rows).items() if v>1)
def average_basket(rows): return [(mean(r[-1] for r in rows),)]
def region_city(rows):
    return {region:{city:sum(1 for r in rows if r[4]==region and r[5]==city) for city in sorted({r[5] for r in rows if r[4]==region})} for region in sorted({r[4] for r in rows})}
QUERIES={
'revenue_category':'SELECT category,SUM(price) FROM sales GROUP BY category ORDER BY category',
 'top_customers':'SELECT customer,SUM(price) AS total FROM sales GROUP BY customer ORDER BY total DESC,customer LIMIT 3',
 'partition':"SELECT CASE WHEN price>=1000 THEN 'high' ELSE 'low' END AS band,id FROM sales ORDER BY band,id",
 'monthly':'SELECT month,SUM(price) FROM sales GROUP BY month ORDER BY month',
 'repeat_customers':'SELECT customer,COUNT(*) FROM sales GROUP BY customer HAVING COUNT(*)>1 ORDER BY customer',
 'average_basket':'SELECT AVG(price) FROM sales',
 'region_city':'SELECT region,city,COUNT(*) FROM sales GROUP BY region,city ORDER BY region,city'}
if __name__=='__main__':
    rows=list(clean(RAW)); db=sqlite3.connect(':memory:')
    db.execute('CREATE TABLE sales(id INT,customer TEXT,category TEXT,month TEXT,region TEXT,city TEXT,price INT)')
    db.executemany('INSERT INTO sales VALUES(?,?,?,?,?,?,?)',rows)
    results={f.__name__:f(rows) for f in (revenue_category,top_customers,partition,monthly,repeat_customers,average_basket)}
    results['region_city']=[(r,c,n) for r,cities in region_city(rows).items() for c,n in cities.items()]
    with open('sales_reconciliation.csv','w',newline='',encoding='utf-8') as f:
        w=csv.writer(f); w.writerow(['Metric','Python','SQL (SQLite)','Difference'])
        for name,py in results.items():
            sql=db.execute(QUERIES[name]).fetchall(); match=py==sql
            w.writerow([name,py,sql,'None' if match else 'Mismatch']); print(name,py,sql,match); assert match
    db.close()
    sqlserver={**QUERIES,'top_customers':'SELECT TOP (3) customer,SUM(price) AS total FROM sales GROUP BY customer ORDER BY total DESC,customer','average_basket':'SELECT AVG(CAST(price AS decimal(18,2))) FROM sales'}
    with open('sales_sql_server.sql', 'w', encoding='utf-8') as f:
        f.write('-- Sample schema: sales(id,customer,category,month,region,city,price); exclude missing prices.\n'+ '\n\n'.join(q.replace('FROM sales','FROM sales WHERE price IS NOT NULL')+';' for q in sqlserver.values()))
    with open('sales_note.txt', 'w', encoding='utf-8') as f:
        f.write('All seven sample metrics match SQLite. SQL Server queries supplied but not executed against Day 6 data. High-value threshold: 1000; one row per order; missing prices excluded. A plain loop is better when validation, logging or multiple steps are needed.')
