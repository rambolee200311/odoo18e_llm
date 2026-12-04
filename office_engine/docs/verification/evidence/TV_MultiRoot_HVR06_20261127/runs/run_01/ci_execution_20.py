agg=defaultdict(lambda:[0.0,0.0])
for bill,ref,d,code,name,q in in_rows:
    agg[(d.strftime('%Y-%m'),code,name)][0]+=q
for bill,ref,d,code,name,q in out_rows:
    agg[(d.strftime('%Y-%m'),code,name)][1]+=q
summary=[]
for (m,code,name),(iq,oq) in sorted(agg.items()):
    summary.append([m,code,name,iq,oq,iq-oq])
len(summary), summary[:3], summary[-3:]
