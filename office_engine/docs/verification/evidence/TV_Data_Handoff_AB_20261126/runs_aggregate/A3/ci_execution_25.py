# Build locations keyed by inbound order ID using explicit relation identities and pair order.
picking_to_order_id={pid: rel[0] for pid, rel in root_by_picking.items() if rel}
loc_by_order2=defaultdict(list)
for pid, mlid in ds['relations']['move_lines']['pairs']:
    oid=picking_to_order_id.get(pid)
    if oid is None:
        continue
    rec=ml_by_id[mlid]
    loc=rec.get('location_dest_id')
    locname=loc[1] if isinstance(loc,list) and len(loc)>1 else None
    if locname and locname not in loc_by_order2[oid]:
        loc_by_order2[oid].append(locname)
loc_by_order2[1371], len(loc_by_order2)
