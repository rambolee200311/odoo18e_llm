from xml.etree.ElementTree import QName
MAIN='http://schemas.openxmlformats.org/spreadsheetml/2006/main'
ET.register_namespace('', MAIN)
# reparse fresh
sheetxml=ET.fromstring(zf.read('xl/worksheets/sheet1.xml'))
dim=sheetxml.find(f'{{{MAIN}}}dimension')
dim.set('ref','A1:H226')
autof=sheetxml.find(f'{{{MAIN}}}autoFilter')
if autof is not None:
    autof.set('ref','A1:H226')
# add H width col
cols=sheetxml.find(f'{{{MAIN}}}cols')
if cols is None:
    cols=ET.Element(f'{{{MAIN}}}cols')
    # insert before sheetData
    children=list(sheetxml)
    idx=next((i for i,ch in enumerate(children) if ch.tag==f'{{{MAIN}}}sheetData'), len(children))
    sheetxml.insert(idx, cols)
# only add if no col min=max=8
if not any(c.get('min')=='8' and c.get('max')=='8' for c in cols):
    ET.SubElement(cols, f'{{{MAIN}}}col', {'width':'32','customWidth':'1','min':'8','max':'8'})
# helper
def set_inline(cell, value, style=None):
    for child in list(cell):
        cell.remove(child)
    if style is not None:
        cell.set('s',str(style))
    cell.set('t','inlineStr')
    isel=ET.SubElement(cell, f'{{{MAIN}}}is')
    t=ET.SubElement(isel, f'{{{MAIN}}}t')
    t.text=str(value)
# data rows
sheetData=sheetxml.find(f'{{{MAIN}}}sheetData')
row_elems=list(sheetData)
# header
header=row_elems[0]
hcell=ET.Element(f'{{{MAIN}}}c', {'r':'H1','s':'1','t':'inlineStr'})
set_inline(hcell,'目标位置',style=1)
header.append(hcell)
# rows
for row in row_elems[1:]:
    rnum=int(row.get('r'))
    # get E cell
    ecell=next((c for c in row if c.get('r')==f'E{rnum}'), None)
    oid=int(cell_text(ecell)) if ecell is not None and cell_text(ecell) else None
    loctext='、'.join(loc_by_order2.get(oid, [])) if oid is not None else ''
    if loctext:
        h=ET.Element(f'{{{MAIN}}}c', {'r':f'H{rnum}','s':'2','t':'inlineStr'})
        set_inline(h,loctext,style=2)
        row.append(h)
# output zip
out='/mnt/data/completed_inbound_orders.xlsx'
with zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED) as zout:
    for item in zf.infolist():
        content=zf.read(item.filename)
        if item.filename=='xl/worksheets/sheet1.xml':
            content=ET.tostring(sheetxml, encoding='utf-8', xml_declaration=True)
        zout.writestr(item, content)
out, os.path.getsize(out)
