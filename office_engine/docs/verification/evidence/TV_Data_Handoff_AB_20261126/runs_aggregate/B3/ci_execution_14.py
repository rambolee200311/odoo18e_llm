def get_locs(rec):
    sp=(rec.get('relations') or {}).get('stock_picking_id') or {}
    ml=(sp.get('relations') or {}).get('move_line_ids') or []
    out=[]
    for line in ml:
        loc=(line.get('fields') or {}).get('location_dest_id')
        if isinstance(loc,dict) and loc.get('complete_name'):
            out.append(loc['complete_name'])
    return list(dict.fromkeys(out))
m={rec['record_id']:get_locs(rec) for rec in root['records']}
print(len(m), sum(bool(v) for v in m.values()), max(map(len,m.values())))
print(list(m.items())[:5])
print([x for x in m.items() if len(x[1])>1][:10])
