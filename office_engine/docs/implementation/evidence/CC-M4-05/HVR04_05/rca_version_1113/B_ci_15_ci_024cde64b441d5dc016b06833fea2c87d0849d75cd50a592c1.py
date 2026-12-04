import json, zipfile, os, html, re
from xml.sax.saxutils import escape as xescape

input_xlsx = "/mnt/data/cdcdfdd441249e7a780827e014a6085c-input.xlsx"
json_path = "/mnt/data/file-2HEyB3UnFSBTyKRSFutUTf-dataset.json"
output_xlsx = "/mnt/data/completed_workbook.xlsx"

with open(json_path, "r", encoding="utf-8") as f:
    payload = json.load(f)

records = payload["dataset"]["root"]["records"]
projection = payload["provider_projection"]["worksheets"][0]
assert len(records) == 225

visible_columns = projection["visible_columns"]
identity_column = projection["identity_columns"][0]
assert identity_column["hidden"] is True
assert identity_column["value_from"] == "record_id"

# Use the projection's root_rows for the supplied identity values.
root_rows = payload["provider_projection"]["root_rows"]
assert len(root_rows) == len(records)

def col_letter(n):
    s = ""
    while n:
        n, rem = divmod(n - 1, 26)
        s = chr(65 + rem) + s
    return s

def inline_string_cell(ref, value, style=None):
    style_attr = f' s="{style}"' if style is not None else ""
    text = "" if value is None else str(value)
    return f'<c r="{ref}" t="inlineStr"{style_attr}><is><t>{xescape(text)}</t></is></c>'

def number_cell(ref, value, style=None):
    style_attr = f' s="{style}"' if style is not None else ""
    return f'<c r="{ref}"{style_attr}><v>{xescape(str(value))}</v></c>'

# Header row + 225 data rows; visible columns A:D, hidden identity column E.
headers = [c["label"] for c in visible_columns] + [identity_column["header"]]
row_xml = []
row_xml.append(
    '<row r="1">' +
    "".join(inline_string_cell(f"{col_letter(i+1)}1", h, style=1) for i, h in enumerate(headers)) +
    '</row>'
)

for row_num, (record, root_row) in enumerate(zip(records, root_rows), start=2):
    cells = []
    for col_num, col_def in enumerate(visible_columns, start=1):
        field = col_def["source_field"]
        value = record[field]
        ref = f"{col_letter(col_num)}{row_num}"
        if isinstance(value, bool):
            cells.append(number_cell(ref, 1 if value else 0))
        elif isinstance(value, (int, float)) and not isinstance(value, bool):
            cells.append(number_cell(ref, value))
        else:
            cells.append(inline_string_cell(ref, value))
    identity_ref = f"{col_letter(len(headers))}{row_num}"
    identity_value = root_row["record_id"]
    cells.append(number_cell(identity_ref, identity_value))
    row_xml.append(f'<row r="{row_num}">' + "".join(cells) + '</row>')

sheet_name = xescape(projection["name"])
sheet_xml = f'''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">
  <dimension ref="A1:E{len(records)+1}"/>
  <sheetViews>
    <sheetView workbookViewId="0">
      <pane ySplit="1" topLeftCell="A2" activePane="bottomLeft" state="frozen"/>
      <selection pane="bottomLeft" activeCell="A2" sqref="A2"/>
    </sheetView>
  </sheetViews>
  <cols>
    <col min="1" max="1" width="20" customWidth="1"/>
    <col min="2" max="2" width="16" customWidth="1"/>
    <col min="3" max="3" width="14" customWidth="1"/>
    <col min="4" max="4" width="12" customWidth="1"/>
    <col min="5" max="5" hidden="1" width="14" customWidth="1"/>
  </cols>
  <sheetData>
    {''.join(row_xml)}
  </sheetData>
  <autoFilter ref="A1:D{len(records)+1}"/>
</worksheet>'''

workbook_xml = f'''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"
 xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">
  <sheets><sheet name="{sheet_name}" sheetId="1" r:id="rId1"/></sheets>
</workbook>'''

# Add minimal styles for a readable header and preserve a valid XLSX package.
styles_xml = '''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">
  <fonts count="2">
    <font><sz val="11"/><name val="Calibri"/></font>
    <font><b/><sz val="11"/><color rgb="FFFFFFFF"/><name val="Calibri"/></font>
  </fonts>
  <fills count="2">
    <fill><patternFill patternType="none"/></fill>
    <fill><patternFill patternType="solid"><fgColor rgb="FF1F4E78"/><bgColor indexed="64"/></patternFill></fill>
  </fills>
  <borders count="1"><border><left/><right/><top/><bottom/><diagonal/></border></borders>
  <cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs>
  <cellXfs count="2">
    <xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0"/>
    <xf numFmtId="0" fontId="1" fillId="1" borderId="0" xfId="0" applyFont="1" applyFill="1"/>
  </cellXfs>
</styleSheet>'''

content_types_xml = '''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
  <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
  <Default Extension="xml" ContentType="application/xml"/>
  <Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>
  <Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>
  <Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>
</Types>'''

rels_xml = '''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/>
</Relationships>'''

workbook_rels_xml = '''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/>
  <Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>
</Relationships>'''

with zipfile.ZipFile(input_xlsx, "r") as zin, zipfile.ZipFile(output_xlsx, "w", zipfile.ZIP_DEFLATED) as zout:
    for item in zin.infolist():
        if item.filename in {"xl/workbook.xml", "xl/worksheets/sheet1.xml", "[Content_Types].xml", "_rels/.rels", "xl/_rels/workbook.xml.rels"}:
            continue
        zout.writestr(item, zin.read(item.filename))
    zout.writestr("[Content_Types].xml", content_types_xml)
    zout.writestr("_rels/.rels", rels_xml)
    zout.writestr("xl/workbook.xml", workbook_xml)
    zout.writestr("xl/_rels/workbook.xml.rels", workbook_rels_xml)
    zout.writestr("xl/worksheets/sheet1.xml", sheet_xml)
    zout.writestr("xl/styles.xml", styles_xml)
