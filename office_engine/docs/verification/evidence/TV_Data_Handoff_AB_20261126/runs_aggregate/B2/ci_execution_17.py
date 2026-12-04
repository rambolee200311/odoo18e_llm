records=root['records']
mapping={}
for rec in records:
    locs=[]
    sp=rec.get('relations',{}).get('stock_picking_id',{})
    for ml in sp.get('relations',{}).get('move_line_ids',[]) or []:
        loc=ml.get('fields',{}).get('location_dest_id',{}).get('complete_name')
        if loc is not None and loc not in locs:
            locs.append(loc)
    mapping[str(rec['record_id'])]='、'.join(locs)
list(mapping.items())[:5], len(mapping), [v for v in mapping.values() if v][:10]
