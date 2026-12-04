from copy import copy
input_xlsx='/mnt/data/d021a8ba5ac3f2ee229951c96fe6d3dd-input.xlsx'
out='/mnt/data/completed_inbound_orders.xlsx'
# Reload fresh
wb=openpyxl.load_workbook(input_xlsx)
ws=wb['入库订单']
before=[[ws.cell(r,c).value for c in range(1,ws.max_column+1)] for r in range(1,ws.max_row+1)]

newname='入库明细位置'
if newname in wb.sheetnames:
    del wb[newname]
dws=wb.create_sheet(newname)

headers=['订单编号','Ref','目标位置','__office_order_id','__office_detail_id']
for c,h in enumerate(headers,1):
    cell=dws.cell(1,c,h)
    # copy header style from existing header, if available
    src=ws.cell(1,1 if c<=3 else 5)
    cell._style=copy(src._style)
    if src.has_style:
        cell.font=copy(src.font); cell.fill=copy(src.fill); cell.border=copy(src.border)
        cell.alignment=copy(src.alignment); cell.number_format=src.number_format; cell.protection=copy(src.protection)
# fill rows in detail record order
for r_idx, det in enumerate(rel['records'], start=2):
    did=det['id']
    oid=detail_to_order[did] # explicit root relation via root move_line_ids
    onum, rootid, moveids=order_meta[oid]
    meta=order_by_id[oid]
    # sanity explicit order number/ref from workbook identity
    assert meta['order']==onum
    loc=det.get('location_dest_id')
    loc_val = loc[1] if isinstance(loc,list) and len(loc)>1 else (loc if isinstance(loc,str) else None)
    vals=[meta['order'],meta['ref'],loc_val,oid,did]
    for c,v in enumerate(vals,1):
        dws.cell(r_idx,c,v)

# hide identity cols
dws.column_dimensions['D'].hidden=True
dws.column_dimensions['E'].hidden=True
# widths
for col,width in {'A':22,'B':24,'C':28,'D':18,'E':18}.items():
    dws.column_dimensions[col].width=width
dws.freeze_panes='A2'
dws.auto_filter.ref=f"A1:C{len(rel['records'])+1}"
dws.sheet_view.showGridLines=False

wb.save(out)

# verify reload existing values and new sheet
wb2=openpyxl.load_workbook(out)
ws2=wb2['入库订单']
after=[[ws2.cell(r,c).value for c in range(1,ws2.max_column+1)] for r in range(1,ws2.max_row+1)]
len(before), len(after), before==after, wb2.sheetnames, wb2[newname].max_row, wb2[newname].max_column, wb2[newname].column_dimensions['D'].hidden, wb2[newname].column_dimensions['E'].hidden
