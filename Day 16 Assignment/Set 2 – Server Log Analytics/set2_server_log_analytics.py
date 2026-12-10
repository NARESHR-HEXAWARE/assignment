from datetime import datetime
from itertools import groupby, chain, islice
from collections import defaultdict
from functools import reduce
import tracemalloc
import os

def records(path, errors=None):
    with open(path, encoding="utf-8") as f:
        for n,line in enumerate(f,1):
            try:
                stamp,level,service,ms=line.strip().split('|')
                stamp=datetime.fromisoformat(stamp); ms=int(ms)
                if ms<0 or not service or level not in {'INFO','ERROR'}: raise ValueError('Invalid record')
            except ValueError as exc:
                if errors is not None: errors.append((n,str(exc)))
                continue
            yield stamp,level,service,ms

def sample(path,n):
    with open(path, 'w', encoding='utf-8') as f:
        for i in range(n):
            f.write(f'2026-10-14T{i%24:02}:00:00|{"ERROR" if i%3==0 else "INFO"}|{["auth","billing","web"][i%3]}|{100+i%500}\n' if i%97 else 'malformed\n')

def comprehension(path): return [r for r in records(path) if r[1]=='ERROR']
def loop(path):
    result=[]
    for r in records(path):
        if r[1]=='ERROR': result.append(r)
    return result

def measure(fn,path):
    tracemalloc.start(); result=fn(path); _,peak=tracemalloc.get_traced_memory(); tracemalloc.stop()
    return len(result),peak

if __name__=='__main__':
    path='server.log'; bad=[]
    data=list(records(path,bad)); errors=[r for r in data if r[1]=='ERROR']
    hour=lambda r:r[0].replace(minute=0,second=0,microsecond=0)
    counts={str(k):sum(1 for _ in g) for k,g in groupby(sorted(errors,key=hour),key=hour)}
    first=list(islice(chain(errors[:5],errors[5:]),10))
    grouped=defaultdict(list); timings=defaultdict(list)
    for r in errors: grouped[r[2]].append(r)
    for r in data: timings[r[2]].append(r[3])
    averages={k:sum(v)/len(v) for k,v in timings.items()}
    maximum=reduce(max,(r[3] for r in data),0); assert maximum==max(r[3] for r in data)
    large='benchmark.log'; sample(large,100000)
    a,b=measure(comprehension,large),measure(loop,large); assert a[0]==b[0]
    os.remove(large)
    note=f'Comprehension count/peak bytes: {a}\nLoop count/peak bytes: {b}\nBoth materialize a list; memory is O(n). Comprehension is concise; loops suit logging and complex branching.'
    with open('log_comparison.txt', 'w', encoding='utf-8') as f:
        f.write(note)
    print('Hourly errors:',counts,'\nFirst ten:',first,'\nErrors by service:',{k:len(v) for k,v in grouped.items()},'\nAverage ms:',averages,'\nMax:',maximum,'\nMalformed:',bad,'\n',note)
