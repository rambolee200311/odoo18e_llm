details=[]
for root in records:
    order_id=root['record_id']
    picking=root.get('relations',{}).get('stock_picking_id')
    if not picking: continue
    for d in picking.get('relations',{}).get('move_line_ids',[]) or []:
        details.append((order_id,d.get('record_id'),d.get('fields',{}).get('location_dest_id',{}).get('complete_name') if d.get('fields',{}).get('location_dest_id') else None))
len(details), details[:3], sum(1 for x in details if not x[2])
