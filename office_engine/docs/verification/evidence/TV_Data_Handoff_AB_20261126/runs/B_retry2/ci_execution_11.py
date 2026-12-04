records=root['records']
sum(len((r.get('relations') or {}).get('stock_picking_id',{}).get('relations',{}).get('move_line_ids',[]) or []) for r in records), len(records)
