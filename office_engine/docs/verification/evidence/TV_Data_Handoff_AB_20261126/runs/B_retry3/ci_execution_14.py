records=root['records']
detail_count=sum(len((r.get('relations',{}).get('stock_picking_id') or {}).get('relations',{}).get('move_line_ids',[]) or []) for r in records)
detail_count, len(records), collections.Counter(len((r.get('relations',{}).get('stock_picking_id') or {}).get('relations',{}).get('move_line_ids',[]) or []) for r in records)
