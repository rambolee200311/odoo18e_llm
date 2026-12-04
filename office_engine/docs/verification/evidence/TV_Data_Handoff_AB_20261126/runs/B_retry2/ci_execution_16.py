from copy import copy
# Build mapping from original worksheet explicit identity
order_map={}
headers=[ws.cell(1,c).value for c in range(1,ws.max_column+1)]
idx_order=headers.index('订单编号')+1
idx_ref=headers.index('Ref')+1
idx_record=headers.index('__office_record_id')+1
for row in range(2, ws.max_row+1):
    rid=ws.cell(row, idx_record).value
    order_map[rid]=(ws.cell(row, idx_order).value, ws.cell(row, idx_ref).value)

# Create sheet
if '入库明细位置' in wb.sheetnames:
    del wb['入库明细位置']
dws=wb.create_sheet('入库明细位置')
visible_headers=['订单编号','Ref','目标位置']
hidden_headers=['__office_order_id','__office_detail_id']
for c,h in enumerate(visible_headers+hidden_headers,1):
    cell=dws.cell(1,c,h)
    # style header from original
    src=ws.cell(1,1)
    cell._style=copy(src._style)
    if src.has_style:
        cell.font=copy(src.font); cell.fill=copy(src.fill); cell.border=copy(src.border)
        cell.alignment=copy(src.alignment); cell.number_format=src.number_format; cell.protection=copy(src.protection)

outrow=2
for r in records:
    order_rid=r.get('record_id')
    if order_rid not in order_map:
        raise ValueError(f"Missing workbook order identity {order_rid}")
    order_no, ref=order_map[order_rid]
    for m in get_moves(r):
        detail_id=m.get('record_id')
        if detail_id is None:
            raise ValueError(f"Detail without record_id for order {order_rid}")
        f=m.get('fields') or {}
        loc=f.get('location_dest_id')
        target=''
        if loc:
            target=loc.get('complete_name','') if isinstance(loc,dict) else loc
        vals=[order_no,ref,target,order_rid,detail_id]
        for c,v in enumerate(vals,1):
            dws.cell(outrow,c,v)
        outrow += 1

# hide identity columns
dws.column_dimensions['D'].hidden=True
dws.column_dimensions['E'].hidden=True
dws.freeze_panes='A2'
dws.auto_filter.ref=f"A1:E{outrow-1}"
for col,width in {'A':22,'B':24,'C':32,'D':18,'E':18}.items():
    dws.column_dimensions[col].width=width

out_path='/mnt/data/completed_inbound_orders.xlsx'
wb.save(out_path)
outrow-2, os.path.getsize(out_path)
