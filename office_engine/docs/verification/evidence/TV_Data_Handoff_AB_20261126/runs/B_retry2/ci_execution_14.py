missing=[]
for r in records:
    for m in get_moves(r):
        f=m.get('fields') or {}
        if 'location_dest_id' not in f or not f.get('location_dest_id'):
            missing.append((r['record_id'],m.get('record_id'),f))
len(missing), missing[:3]
