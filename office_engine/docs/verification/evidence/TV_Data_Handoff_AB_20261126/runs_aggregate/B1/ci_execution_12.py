import json, shutil, copy
from openpyxl import load_workbook
from openpyxl.utils import get_column_letter

input_xlsx = "/mnt/data/d021a8ba5ac3f2ee229951c96fe6d3dd-input.xlsx"
source_json = "/mnt/data/file-BFtQS7HgC8iWiCkQVTL9Up-dataset.json"
output_xlsx = "/mnt/data/completed_inbound_orders.xlsx"

# Read the explicit relation graph from dataset.json.
with open(source_json, "r", encoding="utf-8") as f:
    payload = json.load(f)

records = payload["dataset"]["root"]["records"]
target_by_order_id = {}

for record in records:
    order_id = record["record_id"]
    names = []
    picking = record.get("relations", {}).get("stock_picking_id")
    if picking:
        move_lines = picking.get("relations", {}).get("move_line_ids", []) or []
        for move_line in move_lines:
            location = move_line.get("fields", {}).get("location_dest_id")
            if location and location.get("complete_name"):
                names.append(location["complete_name"])

    seen = set()
    distinct_names = []
    for name in names:
        if name not in seen:
            seen.add(name)
            distinct_names.append(name)
    target_by_order_id[order_id] = "、".join(distinct_names)

# Update only the existing 入库订单 worksheet.
wb = load_workbook(input_xlsx)
ws = wb["入库订单"]

# Append exactly one new column, preserving the original worksheet and rows.
new_col = ws.max_column + 1
ws.cell(row=1, column=new_col, value="目标位置")

# Match the new header/data column style to the adjacent existing column.
source_col = new_col - 1
for row in range(1, ws.max_row + 1):
    src = ws.cell(row=row, column=source_col)
    dst = ws.cell(row=row, column=new_col)
    if src.has_style:
        dst._style = copy.copy(src._style)
    if src.number_format:
        dst.number_format = src.number_format
    if src.alignment:
        dst.alignment = copy.copy(src.alignment)
    if src.protection:
        dst.protection = copy.copy(src.protection)

# Preserve the existing seven columns and associate by explicit record identity.
record_id_col = 5  # __office_record_id
for row in range(2, ws.max_row + 1):
    order_id = ws.cell(row=row, column=record_id_col).value
    ws.cell(row=row, column=new_col, value=target_by_order_id.get(order_id, ""))

# Match the existing adjacent column width.
src_letter = get_column_letter(source_col)
dst_letter = get_column_letter(new_col)
if ws.column_dimensions[src_letter].width is not None:
    ws.column_dimensions[dst_letter].width = ws.column_dimensions[src_letter].width

wb.save(output_xlsx)

# Validate structural requirements.
check = load_workbook(output_xlsx, data_only=False)
check_ws = check["入库订单"]
assert check.sheetnames == ["入库订单"]
assert check_ws.max_row == 226 and check_ws.max_column == 8
assert [check_ws.cell(1, c).value for c in range(1, 8)] == [
    "订单编号", "Ref", "订单日期", "托盘数量",
    "__office_record_id", "是否完成入库", "入库单完成日期"
]
assert check_ws.cell(1, 8).value == "目标位置"
