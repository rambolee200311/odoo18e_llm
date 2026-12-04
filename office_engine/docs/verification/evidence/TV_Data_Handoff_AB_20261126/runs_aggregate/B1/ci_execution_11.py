records=root['records']
mapping={}
for r in records:
    rid=r['record_id']
    names=[]
    rel=r.get('relations',{}).get('stock_picking_id')
    if rel:
        for ml in rel.get('relations',{}).get('move_line_ids',[]) or []:
            loc=ml.get('fields',{}).get('location_dest_id')
            if loc and loc.get('complete_name'):
                names.append(loc['complete_name'])
    seen=set(); distinct=[]
    for n in names:
        if n not in seen:
            seen.add(n); distinct.append(n)
    mapping[rid]='、'.join(distinct)
len(mapping), sum(v=='' for v in mapping.values()), list(mapping.items())[:5]
