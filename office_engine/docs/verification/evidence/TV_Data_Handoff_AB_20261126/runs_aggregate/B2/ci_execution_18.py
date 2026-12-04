mapping={}
for rec in records:
    locs=[]
    sp=(rec.get('relations') or {}).get('stock_picking_id') or {}
    rel=sp.get('relations') or {}
    for ml in rel.get('move_line_ids') or []:
        loc=((ml.get('fields') or {}).get('location_dest_id') or {}).get('complete_name')
        if loc is not None and loc not in locs:
            locs.append(loc)
    mapping[str(rec['record_id'])]='、'.join(locs)
len(mapping), sum(bool(v) for v in mapping.values()), [ (k,v) for k,v in mapping.items() if v][:10]
