import json, os
from datetime import datetime
from collections import defaultdict
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.table import Table, TableStyleInfo
from openpyxl.formatting.rule import ColorScaleRule
from openpyxl.freeze_panes import Worksheet

src_path = "/mnt/data/file-KGdvz9Q5ctXtdQWbhNBecK-dataset.json"
with open(src_path, "r", encoding="utf-8") as f:
    dataset = json.load(f)

inbound_root = next(r["root"] for r in dataset["roots"] if r["root"]["model"] == "world.depot.inbound.order")
outbound_root = next(r["root"] for r in dataset["roots"] if r["root"]["model"] == "world.depot.outbound.order")

start_date, end_date = "2026-06-01", "2026-09-30"
inbound_rows, outbound_rows = [], []

for order in inbound_root["records"]:
    f = order["fields"]
    d = f.get("date")
    if d and start_date <= d <= end_date:
        for line in order.get("relations", {}).get("order_lines", []):
            for item in line.get("relations", {}).get("product_items", []):
                pf = item.get("relations", {}).get("products", {}).get("fields", {})
                inbound_rows.append([
                    f.get("billno"), f.get("reference"),
                    datetime.strptime(d, "%Y-%m-%d"),
                    pf.get("default_code"), pf.get("name"),
                    item.get("fields", {}).get("quantity")
                ])

for order in outbound_root["records"]:
    f = order["fields"]
    d = f.get("date")
    if d and start_date <= d <= end_date:
        for line in order.get("relations", {}).get("order_lines", []):
            pf = line.get("relations", {}).get("products", {}).get("fields", {})
            outbound_rows.append([
                f.get("billno"), f.get("reference"),
                datetime.strptime(d, "%Y-%m-%d"),
                pf.get("default_code"), pf.get("name"),
                line.get("fields", {}).get("quantity")
            ])

agg = defaultdict(lambda: [0, 0])
in_order_counts, out_order_counts = defaultdict(set), defaultdict(set)
for r in inbound_rows:
    m = r[2].strftime("%Y-%m")
    agg[(m, r[3], r[4])][0] += r[5] or 0
    in_order_counts[m].add(r[0])
for r in outbound_rows:
    m = r[2].strftime("%Y-%m")
    agg[(m, r[3], r[4])][1] += r[5] or 0
    out_order_counts[m].add(r[0])

summary_rows = [[m, c, n, vals[0], vals[1]] for (m, c, n), vals in sorted(agg.items())]
months = ["2026-06", "2026-07", "2026-08", "2026-09"]

wb = Workbook()
ws = wb.active
ws.title = "月度汇总"
wi = wb.create_sheet("入库订单明细")
wo = wb.create_sheet("出库订单明细")

blue = "1F4E78"
header_blue = "5B9BD5"
light_blue = "D9EAF7"
thin = Side(style="thin", color="D9E2F3")

def style_title(ws, cell_range, text):
    ws.merge_cells(cell_range)
    c = ws[cell_range.split(":")[0]]
    c.value = text
    c.fill = PatternFill("solid", fgColor=blue)
    c.font = Font(bold=True, color="FFFFFF", size=14)
    c.alignment = Alignment(horizontal="center", vertical="center")
    ws.row_dimensions[c.row].height = 26

def style_header(ws, row, cols):
    for col in range(1, cols + 1):
        c = ws.cell(row, col)
        c.fill = PatternFill("solid", fgColor=header_blue)
        c.font = Font(bold=True, color="FFFFFF")
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        c.border = Border(bottom=thin)
    ws.row_dimensions[row].height = 22

def style_body(ws, min_row, max_row, max_col):
    for row in ws.iter_rows(min_row=min_row, max_row=max_row, min_col=1, max_col=max_col):
        for c in row:
            c.border = Border(bottom=thin)
            c.alignment = Alignment(vertical="center")
            
style_title(ws, "A1:F1", "HOYMILES 主项目仓储业务月度汇总（2026年6月至9月）")
style_header(ws, 3, 6)
for j, v in enumerate(["月份", "产品编码", "产品名称", "入库数量", "出库数量", "结余数量"], 1):
    ws.cell(3, j).value = v
for i, r in enumerate(summary_rows, 4):
    for j, v in enumerate(r, 1):
        ws.cell(i, j).value = v
    ws.cell(i, 6).value = f"=D{i}-E{i}"
style_body(ws, 4, 3 + len(summary_rows), 6)

style_title(ws, "I1:K1", "各月入库/出库订单数")
style_header(ws, 3, 11)
for j, v in enumerate(["月份", "入库订单数", "出库订单数"], 9):
    ws.cell(3, j).value = v
for i, m in enumerate(months, 4):
    ws.cell(i, 9).value = m
    ws.cell(i, 10).value = len(in_order_counts[m])
    ws.cell(i, 11).value = len(out_order_counts[m])
style_body(ws, 4, 7, 11)

if summary_rows:
    ws.conditional_formatting.add(f"F4:F{3+len(summary_rows)}",
        ColorScaleRule(start_type="min", start_color="F4CCCC",
                       mid_type="percentile", mid_value=50, mid_color="FFF2CC",
                       end_type="max", end_color="D9EAD3"))
    tab = Table(displayName="MonthlySummary", ref=f"A3:F{3+len(summary_rows)}")
    tab.tableStyleInfo = TableStyleInfo(name="TableStyleMedium2", showRowStripes=True, showColumnStripes=False)
    ws.add_table(tab)
tab2 = Table(displayName="MonthlyOrderCounts", ref="I3:K7")
tab2.tableStyleInfo = TableStyleInfo(name="TableStyleMedium2", showRowStripes=True, showColumnStripes=False)
ws.add_table(tab2)

def build_detail(ws, title, rows, table_name):
    style_title(ws, "A1:F1", title)
    headers = ["订单编号", "Ref", "订单日期", "产品编码", "产品名称", "数量"]
    style_header(ws, 3, 6)
    for j, h in enumerate(headers, 1):
        ws.cell(3, j).value = h
    for i, r in enumerate(rows, 4):
        for j, v in enumerate(r, 1):
            ws.cell(i, j).value = v
    if rows:
        style_body(ws, 4, 3 + len(rows), 6)
        for i in range(4, 4 + len(rows)):
            ws.cell(i, 3).number_format = "yyyy-mm-dd"
            ws.cell(i, 6).number_format = "0.##"
        tab = Table(displayName=table_name, ref=f"A3:F{3+len(rows)}")
        tab.tableStyleInfo = TableStyleInfo(name="TableStyleMedium2", showRowStripes=True, showColumnStripes=False)
        ws.add_table(tab)
    ws.freeze_panes = "A4"
    widths = {"A": 20, "B": 22, "C": 14, "D": 18, "E": 42, "F": 12}
    for col, width in widths.items():
        ws.column_dimensions[col].width = width

build_detail(wi, "入库订单明细", inbound_rows, "InboundOrderDetails")
build_detail(wo, "出库订单明细", outbound_rows, "OutboundOrderDetails")

for col, width in {"A": 14, "B": 18, "C": 42, "D": 14, "E": 14, "F": 14, "I": 14, "J": 14, "K": 14}.items():
    ws.column_dimensions[col].width = width
ws.freeze_panes = "A4"
for row in range(4, 4 + len(summary_rows)):
    ws.cell(row, 4).number_format = "0.##"
    ws.cell(row, 5).number_format = "0.##"
    ws.cell(row, 6).number_format = "0.##"
for row in range(4, 8):
    ws.cell(row, 10).number_format = "0"
    ws.cell(row, 11).number_format = "0"

out_path = "/mnt/data/hvr06_multiroot.xlsx"
wb.save(out_path)
print(f"已生成：{out_path}")
print(f"工作表：月度汇总、入库订单明细、出库订单明细")
