# build location mapping
move_by_id={r['id']: r for r in records}
root_records=ds['root']['records']
by_orderid={}
for rr in root_records:
    oid, oname=rr['inbound_order_id']
    locs=[]
    seen=set()
    for mid in rr.get('move_line_ids', []):
        mr=move_by_id.get(mid)
        if not mr: continue
        loc=mr.get('location_dest_id')
        name=loc[1] if isinstance(loc,list) and len(loc)>1 else (loc if isinstance(loc,str) else None)
        if name and name not in seen:
            seen.add(name); locs.append(name)
    by_orderid[oid]='、'.join(locs)
len(by_orderid), list(by_orderid.items())[:5], sum(bool(v) for v in by_orderid.values())
