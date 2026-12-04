import zipfile, xml.etree.ElementTree as ET, json, os, html, re, shutil, tempfile
from pathlib import Path

input_path = Path('/mnt/data/d021a8ba5ac3f2ee229951c96fe6d3dd-input.xlsx')
json_path = Path('/mnt/data/file-MQvScyJyaWcMUBDWXBnfsx-dataset.json')
output_path = Path('/mnt/data/completed_inbound_orders.xlsx')

# Build target-location values from explicit record identities and nested relationships.
payload = json.loads(json_path.read_text(encoding='utf-8'))
records = payload['dataset']['root']['records']
location_by_record_id = {}
for record in records:
    locations = []
    stock_picking = (record.get('relations') or {}).get('stock_picking_id') or {}
    move_line_relations = stock_picking.get('relations') or {}
    for detail in move_line_relations.get('move_line_ids') or []:
        location = ((detail.get('fields') or {}).get('location_dest_id') or {}).get('complete_name')
        if location is not None and location not in locations:
            locations.append(location)
    location_by_record_id[str(record['record_id'])] = '、'.join(locations)

main_ns = 'http://schemas.openxmlformats.org/spreadsheetml/2006/main'
ET.register_namespace('', main_ns)
ns = {'m': main_ns}

with zipfile.ZipFile(input_path, 'r') as zin:
    sheet_xml = zin.read('xl/worksheets/sheet1.xml')
    root = ET.fromstring(sheet_xml)
    dimension = root.find('m:dimension', ns)
    dimension.set('ref', 'A1:H226')

    cols = root.find('m:cols', ns)
    if cols is not None and not any(c.get('min') == '8' and c.get('max') == '8' for c in cols):
        new_col = ET.Element(f'{{{main_ns}}}col', {
            'width': '24',
            'customWidth': '1',
            'min': '8',
            'max': '8',
        })
        cols.append(new_col)

    sheet_data = root.find('m:sheetData', ns)
    rows = {int(row.get('r')): row for row in sheet_data.findall('m:row', ns)}

    # Read the order identity from column E and add H only.
    def cell_text(cell):
        inline = cell.find('m:is/m:t', ns)
        if inline is not None:
            return inline.text or ''
        value = cell.find('m:v', ns)
        return value.text if value is not None else ''

    order_ids = {}
    for row_num, row in rows.items():
        for cell in row.findall('m:c', ns):
            if cell.get('r') == f'E{row_num}':
                order_ids[row_num] = cell_text(cell)
                break

    if len(order_ids) != 226 or order_ids.get(1) != '__office_record_id':
        raise ValueError('Unexpected worksheet structure or order-identity column.')

    # Header
    header_row = rows[1]
    if header_row.find("m:c[@r='H1']", ns) is None:
        header_cell = ET.Element(f'{{{main_ns}}}c', {'r': 'H1', 's': '1', 't': 'inlineStr'})
        is_el = ET.SubElement(header_cell, f'{{{main_ns}}}is')
        t_el = ET.SubElement(is_el, f'{{{main_ns}}}t')
        t_el.text = '目标位置'
        header_row.append(header_cell)

    # Data rows
    for row_num in range(2, 227):
        row = rows.get(row_num)
        if row is None:
            raise ValueError(f'Missing row {row_num}')
        existing = row.find(f"m:c[@r='H{row_num}']", ns)
        if existing is not None:
            row.remove(existing)
        location_value = location_by_record_id.get(order_ids[row_num], '')
        if location_value:
            cell = ET.Element(f'{{{main_ns}}}c', {
                'r': f'H{row_num}',
                's': '2',
                't': 'inlineStr',
            })
            is_el = ET.SubElement(cell, f'{{{main_ns}}}is')
            t_el = ET.SubElement(is_el, f'{{{main_ns}}}t')
            t_el.text = location_value
            row.append(cell)

    new_sheet_xml = ET.tostring(root, encoding='utf-8', xml_declaration=True)

    with zipfile.ZipFile(output_path, 'w', compression=zipfile.ZIP_DEFLATED) as zout:
        for item in zin.infolist():
            data = new_sheet_xml if item.filename == 'xl/worksheets/sheet1.xml' else zin.read(item.filename)
            zout.writestr(item, data)

# Compact validation of workbook structure and appended values.
with zipfile.ZipFile(output_path, 'r') as zcheck:
    check_root = ET.fromstring(zcheck.read('xl/worksheets/sheet1.xml'))
    assert check_root.find('m:dimension', ns).get('ref') == 'A1:H226'
    check_rows = {int(row.get('r')): row for row in check_root.find('m:sheetData', ns).findall('m:row', ns)}
    assert len(check_rows) == 226
    assert cell_text(check_rows[1].find("m:c[@r='H1']", ns)) == '目标位置'
    assert sum(1 for r in range(2, 227) if check_rows[r].find(f"m:c[@r='H{r}']", ns) is not None) == sum(bool(v) for v in location_by_record_id.values())
