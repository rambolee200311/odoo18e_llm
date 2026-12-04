order_map={}
for r in range(2,ws.max_row+1):
    order_no=ws.cell(r,1).value
    ref=ws.cell(r,2).value
    oid=ws.cell(r,5).value
    order_map[oid]=(order_no,ref)
len(order_map), set(x['fields']['parent.inbound_order_id'][0] for x in ml)-set(order_map), len(set(x['record_id'] for x in ml))
