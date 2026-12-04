import json, copy
from collections import defaultdict
from pathlib import Path
import openpyxl

input_path = Path('/mnt/data/d021a8ba5ac3f2ee229951c96fe6d3dd-input.xlsx')
json_path = Path('/mnt/data/file-H9Gf4VaXeKejRAN5WkwQF2-dataset.json')
output_path = Path('/mnt/data/入库订单_已补充目标位置.xlsx')

with json_path.open('r', encoding='utf-8') as f:
    payload = json.load(f)

dataset = payload['dataset']
root_records = dataset['root']['records']
move_records = dataset['relations']['move_lines']['records']

# Associate move lines to orders through explicit record identities:
# MoveLines.picking_id[0] -> Pickings.id -> Pickings.inbound_order_id[0].
root_by_id = {record['id']: record for record in root_records}
locations_by_order_id = defaultdict(list)

for detail in move_records:
    picking_ref = detail.get('picking_id')
    location_ref = detail.get('location_dest_id')
    if not (isinstance(picking_ref, list) and picking_ref):
        continue
    if not (isinstance(location_ref, list) and len(location_ref) > 1):
        continue

    picking = root_by_id.get(picking_ref[0])
    if picking is None:
        continue

    inbound_ref = picking.get('inbound_order_id')
    if not (isinstance(inbound_ref, list) and inbound_ref):
        continue

    order_id = inbound_ref[0]
    location_name = location_ref[1]
    if location_name not in locations_by_order_id[order_id]:
        locations_by_order_id[order_id].append(location_name)

wb = openpyxl.load_workbook(input_path)
ws = wb['入库订单']

# Append exactly one new column, preserving all existing cells and rows.
new_col = ws.max_column + 1
ws.cell(row=1, column=new_col, value='目标位置')

# Match the existing visual style from the last original column.
for row in range(1, ws.max_row + 1):
    source_cell = ws.cell(row=row, column=new_col - 1)
    target_cell = ws.cell(row=row, column=new_col)
    if source_cell.has_style:
        target_cell._style = copy.copy(source_cell._style)
    if source_cell.number_format:
        target_cell.number_format = source_cell.number_format
    if source_cell.alignment:
        target_cell.alignment = copy.copy(source_cell.alignment)
    if source_cell.protection:
        target_cell.protection = copy.copy(source_cell.protection)

# Populate target locations by the explicit office record identity in column E.
for row in range(2, ws.max_row + 1):
    order_id = ws.cell(row=row, column=5).value
    names = locations_by_order_id.get(order_id, [])
    ws.cell(row=row, column=new_col, value='、'.join(names) if names else None)

# Keep the appended column readable without changing any original column.
ws.column_dimensions[openpyxl.utils.get_column_letter(new_col)].width = max(
    12, min(60, max([len(str(ws.cell(row=r, column=new_col).value or '')) for r in range(1, ws.max_row + 1)] + [12]) + 2)
)

wb.save(output_path)
print(output_path)
