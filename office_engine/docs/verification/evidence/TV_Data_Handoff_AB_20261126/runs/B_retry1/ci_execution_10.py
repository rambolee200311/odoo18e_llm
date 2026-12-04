order_map={}
for r in range(2,ws.max_row+1):
    order_map[ws.cell(r,5).value]= (ws.cell(r,1).value,ws.cell(r,2).value)
missing=[x for x in set(o for o,_,_ in details) if x not in order_map]
len(missing), missing[:5]
