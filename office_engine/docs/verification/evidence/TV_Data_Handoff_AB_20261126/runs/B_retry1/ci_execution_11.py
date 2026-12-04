from copy import copy
out='/mnt/data/completed_inbound_details.xlsx'

# Build explicit identity maps from the existing workbook
order_map={}
for row in range(2, ws.max_row+1):
    order_id=ws.cell(row, 5).value  # __office_record_id
    order_map[order_id]=(ws.cell(row,1).value, ws.cell(row,2).value)

# Recreate the target sheet if needed, without touching the existing worksheet.
if '入库明细位置' in wb.sheetnames:
    del wb['入库明细位置']
detail_ws=wb.create_sheet('入库明细位置')

headers=['订单编号','Ref','目标位置','__office_order_id','__office_detail_id']
for col, header in enumerate(headers, 1):
    cell=detail_ws.cell(1, col, header)
    # Apply a simple header style consistent with the source workbook.
    src=ws.cell(1, min(col, ws.max_column))
    if src.has_style:
        cell._style=copy(src._style)
    if src.font:
        cell.font=copy(src.font)
    if src.fill:
        cell.fill=copy(src.fill)
    if src.border:
        cell.border=copy(src.border)
    if src.alignment:
        cell.alignment=copy(src.alignment)
    if src.number_format:
        cell.number_format=src.number_format

# One row per JSON detail record, preserving JSON traversal order.
for out_row, (order_id, detail_id, target_location) in enumerate(details, start=2):
    order_no, ref = order_map[order_id]
    detail_ws.cell(out_row,1,order_no)
    detail_ws.cell(out_row,2,ref)
    detail_ws.cell(out_row,3,target_location if target_location is not None else '')
    detail_ws.cell(out_row,4,order_id)
    detail_ws.cell(out_row,5,detail_id)

# Hide identity columns; only the three requested business columns remain visible.
detail_ws.column_dimensions['D'].hidden=True
detail_ws.column_dimensions['E'].hidden=True

# Useful presentation settings without adding data.
detail_ws.freeze_panes='A2'
detail_ws.auto_filter.ref=f'A1:E{len(details)+1}'
detail_ws.column_dimensions['A'].width=22
detail_ws.column_dimensions['B'].width=24
detail_ws.column_dimensions['C'].width=28
detail_ws.column_dimensions['D'].width=20
detail_ws.column_dimensions['E'].width=20

wb.save(out)
out
