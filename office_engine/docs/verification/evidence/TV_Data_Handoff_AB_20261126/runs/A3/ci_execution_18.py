order_by_id={ws.cell(r,5).value:{'order':ws.cell(r,1).value,'ref':ws.cell(r,2).value} for r in range(2,ws.max_row+1)}
len(order_by_id), len(set(order_by_id)&set(order_meta)), len(set(order_meta)-set(order_by_id))
