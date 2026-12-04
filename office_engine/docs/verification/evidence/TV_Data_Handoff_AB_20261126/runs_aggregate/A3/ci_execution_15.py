from collections import OrderedDict, defaultdict
loc_by_order=defaultdict(list)
for r in ml_records:
    p=r.get('picking_id')
    if not p: continue
    pid=p[0] if isinstance(p,list) else p
    order_rel=root_by_picking.get(pid)
    if not order_rel:
        continue
    oid=order_rel[0]
    loc=r.get('location_dest_id')
    locname=loc[1] if isinstance(loc,list) and len(loc)>1 else (loc if isinstance(loc,str) else None)
    if locname:
        loc_by_order[oid].append(locname)
# distinct
loc_distinct={oid:list(dict.fromkeys(vals)) for oid,vals in loc_by_order.items()}
len(loc_distinct), list(loc_distinct.items())[:5], max(map(len,loc_distinct.values()))
