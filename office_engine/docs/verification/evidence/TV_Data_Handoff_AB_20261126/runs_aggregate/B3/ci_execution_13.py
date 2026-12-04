def get_locs(rec):
    sp=rec.get('relations',{}).get('stock_picking_id',{})
    ml=sp.get('relations',{}).get('move_line_ids',[])
    out=[]
    for line in ml:
        loc=line.get('fields',{}).get('location_dest_id')
        if isinstance(loc,dict):
            name=loc.get('complete_name')
            if name:
                out.append(name)
    # distinct preserve order
    return list(dict.fromkeys(out))
m={rec['record_id']:get_locs(rec) for rec in root['records']}
print(len(m), sum(bool(v) for v in m.values()), max(map(len,m.values())))
print(list(m.items())[:5])
print([x for x in m.items() if len(x[1])>1][:10])
