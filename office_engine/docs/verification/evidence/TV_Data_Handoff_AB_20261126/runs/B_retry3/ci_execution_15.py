# show sample and unusual
for r in records:
    mls=((r.get('relations',{}).get('stock_picking_id') or {}).get('relations',{}).get('move_line_ids',[]) or [])
    if len(mls)>100:
        print(r['record_id'],len(mls),mls[:2],mls[-1])
