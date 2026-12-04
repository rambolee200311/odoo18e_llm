order_by_id={int(r['E']): (r.get('A',''), r.get('B','')) for r in rows[1:] if r.get('E')}
len(order_by_id), len(pmap), set(i for _,i in pmap.values())-set(order_by_id)
