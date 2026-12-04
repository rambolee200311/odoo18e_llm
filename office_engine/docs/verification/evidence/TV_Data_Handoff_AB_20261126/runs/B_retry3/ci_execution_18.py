missing_loc=0
for r in records:
    for d in ((r.get('relations',{}).get('stock_picking_id') or {}).get('relations',{}).get('move_line_ids',[]) or []):
        f=d.get('fields') or {}
        if not (f.get('location_dest_id') or {}).get('complete_name'):
            missing_loc+=1
missing_loc
