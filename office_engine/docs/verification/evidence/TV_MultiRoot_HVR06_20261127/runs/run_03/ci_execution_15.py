import json, re, os
from datetime import datetime
from collections import defaultdict, OrderedDict
from artifact_tool import Workbook, SpreadsheetFile

# Read all independent root datasets from the mounted JSON file.
src_path = "/mnt/data/file-KGdvz9Q5ctXtdQWbhNBecK-dataset.json"
with open(src_path, "r", encoding="utf-8") as f:
    dataset = json.load(f)

# Extract source records without filtering or deduplicating source rows.
inbound_root = next(r["root"] for r in dataset["roots"] if r["root"]["model"] == "world.depot.inbound.order")
outbound_root = next(r["root"] for r in dataset["roots"] if r["root"]["model"] == "world.depot.outbound.order")

start_date = "2026-06-01"
end_date = "2026-09-30"

inbound_rows = []
outbound_rows = []

for order in inbound_root["records"]:
    fields = order["fields"]
    order_date = fields.get("date")
    if start_date <= order_date <= end_date:
        for line in order.get("relations", {}).get("order_lines", []):
            # Inbound product quantity is carried by the nested product_items relation.
            for item in line.get("relations", {}).get("product_items", []):
                product = item.get("relations", {}).get("products", {})
                pf = product.get("fields", {})
                inbound_rows.append([
                    fields.get("billno"),
                    fields.get("reference"),
                    datetime.strptime(order_date, "%Y-%m-%d"),
                    pf.get("default_code"),
                    pf.get("name"),
                    item.get("fields", {}).get("quantity"),
                ])

for order in outbound_root["records"]:
    fields = order["fields"]
    order_date = fields.get("date")
    if start_date <= order_date <= end_date:
        for line in order.get("relations", {}).get("order_lines", []):
            product = line.get("relations", {}).get("products", {})
            pf = product.get("fields", {})
            outbound_rows.append([
                fields.get("billno"),
                fields.get("reference"),
                datetime.strptime(order_date, "%Y-%m-%d"),
                pf.get("default_code"),
                pf.get("name"),
                line.get("fields", {}).get("quantity"),
            ])

# Monthly/product aggregation, retaining every source detail row.
agg = defaultdict(lambda: [0, 0])
in_order_counts = defaultdict(set)
out_order_counts = defaultdict(set)

for row in inbound_rows:
    month = row[2].strftime("%Y-%m")
    key = (month, row[3], row[4])
    agg[key][0] += row[5] or 0
    in_order_counts[month].add(row[0])

for row in outbound_rows:
    month = row[2].strftime("%Y-%m")
    key = (month, row[3], row[4])
    agg[key][1] += row[5] or 0
    out_order_counts[month].add(row[0])

summary_rows = []
for (month, code, name), (inqty, outqty) in sorted(agg.items(), key=lambda x: (x[0][0], x[0][1])):
    summary_rows.append([month, code, name, inqty, outqty, None])

months = ["2026-06", "2026-07", "2026-08", "2026-09"]
monthly_order_rows = [[m, len(in_order_counts[m]), len(out_order_counts[m])] for m in months]

# Create workbook.
wb = Workbook.create()
summary = wb.worksheets.add("月度汇总")
in_sheet = wb.worksheets.add("入库订单明细")
out_sheet = wb.worksheets.add("出库订单明细")

# Theme/style helpers.
title_fmt = {
    "fill": "#1F4E78",
    "font": {"bold": True, "color": "#FFFFFF", "size": 14},
    "horizontal_alignment": "center",
    "vertical_alignment": "center",
}
header_fmt = {
    "fill": "#5B9BD5",
    "font": {"bold": True, "color": "#FFFFFF"},
    "horizontal_alignment": "center",
    "vertical_alignment": "center",
    "wrap_text": True,
}
subheader_fmt = {
    "fill": "#D9EAF7",
    "font": {"bold": True, "color": "#1F1F1F"},
    "horizontal_alignment": "center",
    "vertical_alignment": "center",
}
thin_border = {
    "style": "continuous",
    "color": "#D9E2F3",
}

# Summary sheet.
summary.merge_cells("A1:F1")
summary.get_range("A1").values = [["HOYMILES 主项目仓储业务月度汇总（2026年6月至9月）"]]
summary.get_range("A1:F1").format = title_fmt
summary.get_range("A1:F1").format.row_height = 26

summary.get_range("A3:F3").values = [["月份", "产品编码", "产品名称", "入库数量", "出库数量", "结余数量"]]
summary.get_range("A3:F3").format = header_fmt

if summary_rows:
    summary.get_range(f"A4:F{3+len(summary_rows)}").values = summary_rows
    # Balance is a workbook formula: current-month inbound minus outbound.
    summary.get_range("F4").formulas = [["=D4-E4"]]
    if len(summary_rows) > 1:
        summary.get_range(f"F4:F{3+len(summary_rows)}").fill_down()

counts_start = 3
summary.merge_cells("I1:K1")
summary.get_range("I1").values = [["各月入库/出库订单数"]]
summary.get_range("I1:K1").format = title_fmt
summary.get_range("I3:K3").values = [["月份", "入库订单数", "出库订单数"]]
summary.get_range("I3:K3").format = header_fmt
summary.get_range("I4:K7").values = monthly_order_rows

# Detail sheets.
detail_headers = [["订单编号", "Ref", "订单日期", "产品编码", "产品名称", "数量"]]
for sheet, title, rows in [
    (in_sheet, "入库订单明细（已确认订单）", inbound_rows),
    (out_sheet, "出库订单明细（已确认订单）", outbound_rows),
]:
    sheet.merge_cells("A1:F1")
    sheet.get_range("A1").values = [[title]]
    sheet.get_range("A1:F1").format = title_fmt
    sheet.get_range("A1:F1").format.row_height = 26
    sheet.get_range("A3:F3").values = detail_headers
    sheet.get_range("A3:F3").format = header_fmt
    if rows:
        sheet.get_range(f"A4:F{3+len(rows)}").values = rows
    sheet.freeze_panes.freeze_rows(3)

# Formatting.
for sheet in [summary, in_sheet, out_sheet]:
    sheet.get_range("A1:K2000").format.vertical_alignment = "center"
    sheet.get_range("A1:K2000").format.borders = {"items": [{"side": "EdgeBottom", "style": "continuous", "color": "#E6EEF7"}]}
    sheet.get_range("A:A").format.column_width = 14
    sheet.get_range("B:B").format.column_width = 18
    sheet.get_range("C:C").format.column_width = 38
    sheet.get_range("D:F").format.column_width = 14
    sheet.get_range("A3:K3").format.row_height = 22

summary.get_range("I:I").format.column_width = 14
summary.get_range("J:K").format.column_width = 14
summary.get_range("D:F").format.number_format = "0.##"
summary.get_range("J:K").format.number_format = "0"
summary.get_range("A4:A2000").format.number_format = "@"

for sheet, n in [(in_sheet, len(inbound_rows)), (out_sheet, len(outbound_rows))]:
    if n:
        sheet.get_range(f"C4:C{3+n}").format.number_format = "yyyy-mm-dd"
        sheet.get_range(f"F4:F{3+n}").format.number_format = "0.##"
    sheet.get_range("A:A").format.column_width = 20
    sheet.get_range("B:B").format.column_width = 22
    sheet.get_range("C:C").format.column_width = 14
    sheet.get_range("D:D").format.column_width = 18
    sheet.get_range("E:E").format.column_width = 42
    sheet.get_range("F:F").format.column_width = 12

summary.freeze_panes.freeze_rows(3)

# Tables for usability.
if summary_rows:
    summary.tables.add(f"A3:F{3+len(summary_rows)}", True, "MonthlySummary")
summary.tables.add("I3:K7", True, "MonthlyOrderCounts")
if inbound_rows:
    in_sheet.tables.add(f"A3:F{3+len(inbound_rows)}", True, "InboundOrderDetails")
if outbound_rows:
    out_sheet.tables.add(f"A3:F{3+len(outbound_rows)}", True, "OutboundOrderDetails")

# Conditional formatting for positive/negative monthly balance.
if summary_rows:
    summary.get_range(f"F4:F{3+len(summary_rows)}").conditional_formats.add_color_scale(
        {"minColor": "#F4CCCC", "midColor": "#FFF2CC", "maxColor": "#D9EAD3"}
    )

# Recalculate if supported by the installed artifact_tool.
if hasattr(wb, "recalculate"):
    wb.recalculate()

# Compact verification.
print(wb.inspect({
    "kind": "table",
    "range": "月度汇总!A1:K10",
    "include": "values,formulas",
    "table_max_rows": 10,
    "table_max_cols": 11,
}).ndjson)

print(wb.inspect({
    "kind": "match",
    "search_term": "#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A",
    "options": {"use_regex": True, "max_results": 50},
    "summary": "final formula error scan",
}).ndjson)

out_path = "/mnt/data/hvr06_multiroot.xlsx"
SpreadsheetFile.export_xlsx(wb).save(out_path)
print(out_path)
