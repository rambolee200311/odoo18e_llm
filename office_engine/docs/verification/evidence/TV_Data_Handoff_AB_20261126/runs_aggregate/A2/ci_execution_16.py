from collections import defaultdict
root_by_id={r['id']:r for r in root['records']}
orderid_to_root={}
for r in root['records']:
    oid_pair=r.get('inbound_order_id')
    if isinstance(oid_pair,list) and oid_pair:
        orderid_to_root[oid_pair[0]]=r
locs=defaultdict(list)
for rec in move['records']:
    pid=rec.get('picking_id')
    loc=rec.get('location_dest_id')
    if not (isinstance(pid,list) and pid and isinstance(loc,list) and len(loc)>1):
        continue
    r=root_by_id.get(pid[0])
    if not r: continue
    oid=r['inbound_order_id'][0]
    name=loc[1]
    if name not in locs[oid]:
        locs[oid].append(name)
len(orderid_to_root), len(locs), len(move['records']), list(locs.items())[:3]
