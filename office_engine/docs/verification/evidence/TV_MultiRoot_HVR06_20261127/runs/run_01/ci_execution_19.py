from collections import defaultdict, Counter
from datetime import datetime, date
start=date(2026,6,1); end=date(2026,9,30)
def norm_date(s): return datetime.strptime(s,'%Y-%m-%d').date()
in_rows=[]; out_rows=[]
in_order_month=defaultdict(set); out_order_month=defaultdict(set)
for f,lf,pf,prod in ins:
    d=norm_date(f['date'])
    if start<=d<=end:
        in_rows.append([f['billno'], f['reference'], d, prod.get('default_code'), prod.get('name'), float(pf['quantity'])])
        in_order_month[d.strftime('%Y-%m')].add(f['billno'])
for f,lf,pf,prod in outs:
    d=norm_date(f['date'])
    if start<=d<=end:
        out_rows.append([f['billno'], f['reference'], d, prod.get('default_code'), prod.get('name'), float(lf['quantity'])])
        out_order_month[d.strftime('%Y-%m')].add(f['billno'])
len(in_rows),len(out_rows), {m:len(v) for m,v in in_order_month.items()}, {m:len(v) for m,v in out_order_month.items()}
