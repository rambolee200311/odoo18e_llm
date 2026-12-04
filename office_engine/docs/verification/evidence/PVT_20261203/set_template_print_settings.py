"""为 PVT-08 测试模板写入真实 XLSX 打印区域及分页参数。"""

from __future__ import annotations

import os
import stat
import tempfile
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET


BOOK = Path("office_engine/docs/verification/evidence/PVT_20261203/fixtures/PVT-08_Unfamiliar_Inventory_Template.xlsx")
MAIN_NS = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
NS = {"x": MAIN_NS}
ET.register_namespace("", MAIN_NS)


def _tag(name: str) -> str:
    """构造 SpreadsheetML 元素标签。"""
    return f"{{{MAIN_NS}}}{name}"


def _patch_sheet(payload: bytes) -> bytes:
    """设置横向适配一页宽高，并保留工作表元素顺序。"""
    root = ET.fromstring(payload)
    sheet_pr = root.find("x:sheetPr", NS)
    if sheet_pr is None:
        sheet_pr = ET.Element(_tag("sheetPr"))
        dimension = root.find("x:dimension", NS)
        root.insert(list(root).index(dimension) if dimension is not None else 0, sheet_pr)
    setup_pr = sheet_pr.find("x:pageSetUpPr", NS)
    if setup_pr is None:
        setup_pr = ET.SubElement(sheet_pr, _tag("pageSetUpPr"))
    setup_pr.set("fitToPage", "1")
    setup_pr.set("autoPageBreaks", "0")

    margins = root.find("x:pageMargins", NS)
    if margins is None:
        margins = ET.Element(_tag("pageMargins"), {
            "left": "0.25", "right": "0.25", "top": "0.5", "bottom": "0.5", "header": "0.2", "footer": "0.2"
        })
        setup = root.find("x:pageSetup", NS)
        root.insert(list(root).index(setup) if setup is not None else len(root), margins)
    setup = root.find("x:pageSetup", NS)
    if setup is None:
        setup = ET.Element(_tag("pageSetup"))
        root.insert(list(root).index(margins) + 1, setup)
    setup.set("paperSize", "9")
    setup.set("orientation", "landscape")
    setup.set("fitToWidth", "1")
    setup.set("fitToHeight", "1")
    return ET.tostring(root, encoding="utf-8", xml_declaration=True)


def _patch_workbook(payload: bytes) -> bytes:
    """将打印区域限定为测试模板的读者视图。"""
    root = ET.fromstring(payload)
    defined = root.find("x:definedNames", NS)
    if defined is None:
        defined = ET.Element(_tag("definedNames"))
        calc_pr = root.find("x:calcPr", NS)
        root.insert(list(root).index(calc_pr) if calc_pr is not None else len(root), defined)
    for existing in list(defined):
        if existing.get("name") == "_xlnm.Print_Area" and existing.get("localSheetId") == "0":
            defined.remove(existing)
    name = ET.SubElement(defined, _tag("definedName"), {"name": "_xlnm.Print_Area", "localSheetId": "0"})
    name.text = "'Inventory Report'!$B$2:$J$13"
    return ET.tostring(root, encoding="utf-8", xml_declaration=True)


def run() -> None:
    """重写归档包中的打印元数据，保持其余部件原样。"""
    temp_fd, temp_name = tempfile.mkstemp(dir=str(BOOK.parent), suffix=".xlsx")
    os.close(temp_fd)
    temp_path = Path(temp_name)
    try:
        with zipfile.ZipFile(BOOK, "r") as source, zipfile.ZipFile(temp_path, "w", zipfile.ZIP_DEFLATED) as target:
            for info in source.infolist():
                payload = source.read(info.filename)
                if info.filename == "xl/worksheets/sheet1.xml":
                    payload = _patch_sheet(payload)
                elif info.filename == "xl/workbook.xml":
                    payload = _patch_workbook(payload)
                target.writestr(info, payload)
        temp_path.replace(BOOK)
        os.chmod(BOOK, stat.S_IRUSR | stat.S_IWUSR)
    finally:
        temp_path.unlink(missing_ok=True)


run()
