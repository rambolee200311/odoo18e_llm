from copy import copy
input_xlsx='/mnt/data/d021a8ba5ac3f2ee229951c96fe6d3dd-input.xlsx'
output_xlsx='/mnt/data/completed_inbound_orders.xlsx'
wb=openpyxl.load_workbook(input_xlsx)

# Remove only if rerun
if '入库明细位置' in wb.sheetnames:
    del wb['入库明细位置']
detail_ws=wb.create_sheet('入库明细位置')

headers=['订单编号','Ref','目标位置','__office_order_id','__office_detail_id']
for c,h in enumerate(headers,1):
    cell=detail_ws.cell(1,c,h)
    # use existing header style where possible
    src=ws.cell(1,1 if c==1 else (2 if c==2 else 1))
    if src.has_style:
        cell._style=copy(src._style)
    if src.number_format:
        cell.number_format=src.number_format

# Explicit relationship resolution:
# move_line.parent_id -> Pickings.record_id -> Pickings.inbound_order_id [order_id, order_number]
# workbook order sheet __office_record_id (order_id) -> Ref and order number
for r_idx, d in enumerate(ml, start=2):
    relation = root_by_record[d['parent_id']]
    order_id, order_number_from_json = relation
    order_number, ref = order_map[order_id]
    if order_number != order_number_from_json:
        raise ValueError(f"Order identity mismatch for detail {d['record_id']}")
    loc = d['fields'].get('location_dest_id')
    target_location = loc[1] if isinstance(loc, list) and len(loc)>1 else (loc if loc not in (None, False) else '')
    vals=[order_number, ref, target_location, order_id, d['record_id']]
    for c,v in enumerate(vals,1):
        detail_ws.cell(r_idx,c,v)

# Hide identity columns
detail_ws.column_dimensions['D'].hidden=True
detail_ws.column_dimensions['E'].hidden=True
# basic widths
for col, width in {'A':20,'B':24,'C':28,'D':18,'E':18}.items():
    detail_ws.column_dimensions[col].width=width
detail_ws.freeze_panes='A2'
detail_ws.auto_filter.ref=f"A1:C{detail_ws.max_row}"

wb.save(output_xlsx)
output_xlsx, detail_ws.max_row, detail_ws.max_column
