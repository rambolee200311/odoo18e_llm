"""以普通 Odoo 用户核对 v1947 的危险品来源和工作簿连续性。"""

from __future__ import annotations

import hashlib
import json
import os
import re
import stat
from pathlib import Path

from openpyxl import load_workbook


ROOT = Path.cwd() / "office_engine/docs/implementation/evidence/CC-M4-08/HVR07_GPT6_SOL_CONT_V1947_20261203"
THREAD_EVIDENCE = ROOT.parent / "HVR07_GPT6_SOL_FINAL_20261203"
ORDER_NUMBER = "OO202611092750"
USER_ID = 2


def _layout_signature(sheet):
    """生成工作表布局签名，用于比较模板、旧 Candidate 和新 Candidate。"""
    return {
        "title": sheet.title,
        "max_row": sheet.max_row,
        "max_column": sheet.max_column,
        "print_area": str(sheet.print_area),
        "orientation": sheet.page_setup.orientation,
        "paper_size": sheet.page_setup.paperSize,
        "fit_to_page": bool(sheet.sheet_properties.pageSetUpPr.fitToPage),
        "fit_width": sheet.page_setup.fitToWidth,
        "fit_height": sheet.page_setup.fitToHeight,
        "merged_ranges": sorted(str(item) for item in sheet.merged_cells.ranges),
        "cell_style_ids": {
            cell.coordinate: cell.style_id
            for row in sheet.iter_rows()
            for cell in row
            if cell.has_style
        },
        "row_heights": {
            str(key): value.height for key, value in sheet.row_dimensions.items()
            if value.height is not None
        },
        "column_widths": {
            str(key): value.width for key, value in sheet.column_dimensions.items()
            if value.width is not None
        },
    }


def run(env):
    """读取订单、产品行和包装来源，并独立核对 v1947 中的改动及布局。"""
    if env.cr.dbname != "odoo18e_llm":
        raise RuntimeError("拒绝在验收开发库之外执行 Oracle 查询。")
    user_env = env(user=USER_ID)
    order_model = user_env["world.depot.outbound.order"]
    order = order_model.search([("billno", "=", ORDER_NUMBER)], limit=2)
    if len(order) != 1:
        raise RuntimeError(f"订单唯一性检查失败：{len(order)} 条。")

    lines = user_env["world.depot.outbound.order.product"].search(
        [("outbound_order_id", "=", order.id)], order="id"
    )
    line_rows = []
    for line in lines:
        product = line.product_id
        line_rows.append({
            "line_id": line.id,
            "product_id": product.id if product else False,
            "product_name": product.name if product else False,
            "default_code": product.default_code if product else False,
            "quantity": line.quantity,
            "un_number": line.un_number or False,
            "is_dg": product.is_dg if product else False,
            "product_un_code": product.un_code if product else False,
            "adr_class": product.adr_class if product else False,
            "adr_class_name": product.adr_class_name if product else False,
            "adr_packing_group": product.adr_packing_group if product else False,
        })
    dg_lines = [item for item in line_rows if str(item["un_number"]) == "3480"]
    if len(dg_lines) != 1 or dg_lines[0]["quantity"] != 2 or not dg_lines[0]["is_dg"]:
        raise RuntimeError("普通用户 ORM Oracle 未确认唯一的 UN 3480 产品行及数量。")

    packs = order.outbound_order_pack_ids
    pack_rows = [{
        "id": pack.id,
        "count": pack.count,
        "length": pack.length,
        "width": pack.width,
        "height": pack.height,
        "volume": pack.volume,
        "gross_weight": pack.gross_weight,
    } for pack in packs]

    old_path = ROOT / "Candidate_v1904.xlsx"
    new_path = ROOT / "Candidate_v1948.xlsx"
    old_wb = load_workbook(old_path, data_only=False)
    new_wb = load_workbook(new_path, data_only=False)
    if old_wb.sheetnames != new_wb.sheetnames or "CMR" not in new_wb.sheetnames:
        raise RuntimeError("工作表名称或顺序发生非预期变化。")

    old_sheet, new_sheet = old_wb["CMR"], new_wb["CMR"]
    changed_cells = []
    for row in range(1, max(old_sheet.max_row, new_sheet.max_row) + 1):
        for column in range(1, max(old_sheet.max_column, new_sheet.max_column) + 1):
            old_value = old_sheet.cell(row, column).value
            new_value = new_sheet.cell(row, column).value
            if old_value != new_value:
                changed_cells.append({
                    "cell": new_sheet.cell(row, column).coordinate,
                    "old": old_value,
                    "new": new_value,
                })
    allowed_cells = {"L27"}
    if {item["cell"] for item in changed_cells} - allowed_cells:
        raise RuntimeError("CMR 工作表出现用户未要求的额外数据单元格变化。")
    changed = {item["cell"]: item for item in changed_cells}
    line = dg_lines[0]
    quantity_text = f"{line['quantity']:g}"
    expected_description = f"UN 3480 | {quantity_text} units\n{line['product_name']}"
    actual_description = str(new_sheet["L27"].value or "")
    normalized_actual = re.sub(r"\s+", "", actual_description)
    if (
        "UN3480" not in normalized_actual
        or f"{quantity_text}units" not in normalized_actual
        or re.sub(r"\s+", "", line["product_name"]) not in normalized_actual
    ):
        raise RuntimeError(f"UN 3480 正文内容与 Oracle 来源不符：expected={expected_description!r}; actual={actual_description!r}; line={line!r}")
    if len(pack_rows) != 1 or old_sheet["W26"].value != new_sheet["W26"].value:
        raise RuntimeError("CMR 包装体积原有公式未保留，或包装记录数量不为一。")
    if old_sheet["W26"].data_type != "f" or new_sheet["W26"].data_type != "f":
        raise RuntimeError("CMR W26 源公式被替换为非公式值。")
    old_review = old_wb["Review notes"]
    new_review = new_wb["Review notes"]
    if old_review["G9"].value != new_review["G9"].value or new_review["G9"].value != "=B9*F9":
        raise RuntimeError("Review notes 体积计算公式没有保留。")
    if pack_rows[0]["count"] * pack_rows[0]["volume"] != 0.96:
        raise RuntimeError("独立 Oracle 包装数量与体积不能支持显示值 0.96。")

    old_layout = _layout_signature(old_sheet)
    new_layout = _layout_signature(new_sheet)
    layout_fields = (
        "title", "max_row", "max_column", "print_area", "orientation", "paper_size",
        "fit_to_page", "fit_width", "fit_height", "merged_ranges", "cell_style_ids",
        "row_heights", "column_widths",
    )
    layout_match = all(old_layout[key] == new_layout[key] for key in layout_fields)
    if not layout_match:
        raise RuntimeError("CMR 模板布局或样式相较 v1904 有未预期变化。")
    if new_layout["orientation"] != "portrait" or str(new_layout["paper_size"]) != "9" or new_layout["fit_height"] != 1:
        raise RuntimeError("CMR 未保持 A4 纵向单页打印设置。")

    # 模板要求的签章与实际收货区域必须为空。
    blank_signature_cells = all(
        new_sheet.cell(row, column).value is None
        for row in range(46, 49)
        for column in range(1, 25)
    )
    if not blank_signature_cells:
        raise RuntimeError("签名、盖章或实际收货确认区出现非空内容。")

    result = {
        "database": env.cr.dbname,
        "user_id": USER_ID,
        "used_sudo": False,
        "order": {"id": order.id, "billno": order.billno},
        "product_line_count": len(line_rows),
        "product_lines": line_rows,
        "un3480_oracle": dg_lines[0],
        "un3480_body_cell": {"cell": "CMR!L27", "value": actual_description, "matches_orm_after_whitespace_normalization": True},
        "pack_count": len(pack_rows),
        "packs": pack_rows,
        "candidate_v1948_sha256": hashlib.sha256(new_path.read_bytes()).hexdigest(),
        "cmr_cell_changes_v1904_to_v1948": changed_cells,
        "changed_cells_limited_to_requested_body_value": {item["cell"] for item in changed_cells}.issubset(allowed_cells),
        "cmr_layout_equal_to_v1904": layout_match,
        "volume_formula_preserved": {"cmr_cell": "W26", "formula": new_sheet["W26"].value, "notes_cell": "Review notes!G9", "notes_formula": new_review["G9"].value},
        "cmr_print_settings": {
            key: new_layout[key] for key in layout_fields if key not in {"cell_style_ids", "merged_ranges", "row_heights", "column_widths"}
        },
        "signature_actual_receipt_cells_blank": blank_signature_cells,
        "unverified_adr_classification_fields_remain_blank": all(
            item["adr_class"] in (False, None, "") and item["adr_packing_group"] in (False, None, "")
            for item in dg_lines
        ),
    }
    output = ROOT / "independent_oracle_v1948.json"
    output.write_text(json.dumps(result, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8")
    os.chmod(output, stat.S_IRUSR | stat.S_IWUSR)
    old_wb.close()
    new_wb.close()
    print(json.dumps(result, ensure_ascii=False, indent=2, default=str))


run(env)
