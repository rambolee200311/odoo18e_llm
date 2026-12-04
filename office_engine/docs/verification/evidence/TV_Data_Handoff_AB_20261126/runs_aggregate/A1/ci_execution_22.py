import json
from artifact_tool import Blob, SpreadsheetFile

input_xlsx = "/mnt/data/d021a8ba5ac3f2ee229951c96fe6d3dd-input.xlsx"
dataset_json = "/mnt/data/file-4D9S8PokUfJmwq5ZkVC1mU-dataset.json"
output_xlsx = "/mnt/data/completed_inbound_orders.xlsx"

# Load the workbook and source dataset.
wb = SpreadsheetFile.import_xlsx(Blob.load(input_xlsx))
with open(dataset_json, "r", encoding="utf-8") as f:
    payload = json.load(f)

ds = payload["dataset"]
root_records = ds["root"]["records"]
move_records = ds["relations"]["move_lines"]["records"]

# Index detail records by their explicit record identity.
move_by_id = {rec["id"]: rec for rec in move_records}

# Resolve each order's locations through the explicit root -> move_line_ids relationships.
locations_by_order_id = {}
for order_record in root_records:
    order_id = order_record["inbound_order_id"][0]
    distinct_locations = []
    seen = set()
    for detail_id in order_record.get("move_line_ids", []):
        detail_record = move_by_id.get(detail_id)
        if detail_record is None:
            continue
        location_value = detail_record.get("location_dest_id")
        if isinstance(location_value, list) and len(location_value) > 1:
            location_name = location_value[1]
        elif isinstance(location_value, str):
            location_name = location_value
        else:
            location_name = None
        if location_name and location_name not in seen:
            seen.add(location_name)
            distinct_locations.append(location_name)
    locations_by_order_id[order_id] = "、".join(distinct_locations)

sheet = wb.worksheets.get_item("入库订单")

# Read the existing seven-column sheet values to preserve row order and scope.
existing = wb.inspect({
    "kind": "table",
    "range": "入库订单!A1:G226",
    "include": "values",
    "table_max_rows": 226,
    "table_max_cols": 7,
})
# The worksheet has 225 data rows, with __office_record_id in column E.
# Populate only the new column H; no existing cells are changed.
sheet.get_range("H1").values = [["目标位置"]]

ids = sheet.get_range("E2:E226").values
new_values = []
for row in ids:
    order_id = row[0] if row else None
    try:
        order_id = int(order_id)
    except (TypeError, ValueError):
        order_id = None
    new_values.append([locations_by_order_id.get(order_id, "")])

sheet.get_range("H2:H226").values = new_values

# Match the new column's basic formatting to the adjacent existing column.
sheet.get_range("G1:G226").copy_to(sheet.get_range("H1:H226"), "formats")

# Restore the requested header text after copying adjacent formatting.
sheet.get_range("H1").values = [["目标位置"]]

# Set a practical width without changing existing columns.
sheet.get_range("H1:H226").format.column_width = 28

# Compact verification and export.
check = wb.inspect({
    "kind": "table",
    "range": "入库订单!A1:H10",
    "include": "values",
    "table_max_rows": 10,
    "table_max_cols": 8,
})
SpreadsheetFile.export_xlsx(wb).save(output_xlsx)
print(output_xlsx)
