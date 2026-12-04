from collections import defaultdict
agg=defaultdict(lambda:[0,0])
for row in in_rows: agg[(row[2].strftime('%Y-%m'),row[3],row[4])][0]+=row[5]
for row in out_rows: agg[(row[2].strftime('%Y-%m'),row[3],row[4])][1]+=row[5]
summary=[[m,c,n,inq,outq,inq-outq] for (m,c,n),(inq,outq) in sorted(agg.items())]
len(summary), summary[:5], summary[-3:]
