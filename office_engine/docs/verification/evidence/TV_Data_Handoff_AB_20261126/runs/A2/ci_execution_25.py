from xml.sax.saxutils import escape, quoteattr

# create rows XML
headers2=["订单编号","Ref","目标位置","__office_order_id","__office_detail_id"]
def inline_cell(ref, text, style=None):
    attrs=f' r="{ref}" t="inlineStr"'
    if style is not None:
        attrs += f' s="{style}"'
    if text is None:
        return f'<c{attrs}/>'
    return f'<c{attrs}><is><t>{escape(str(text))}</t></is></c>'

def num_cell(ref, val, style=None):
    attrs=f' r="{ref}"'
    if style is not None: attrs+=f' s="{style}"'
    return f'<c{attrs}><v>{val}</v></c>'

col_letters=['A','B','C','D','E']
xml_rows=[]
xml_rows.append('<row r="1" ht="22" customHeight="1">'+''.join(inline_cell(f'{c}1',h,1) for c,h in zip(col_letters,headers2))+'</row>')
for idx,(detail_id,oid,order_no,loc) in enumerate(details, start=2):
    refcells=[
        inline_cell(f'A{idx}', order_no, None),
        inline_cell(f'B{idx}', order_by_id[oid][1], None),
        inline_cell(f'C{idx}', loc if loc is not None else '', None),
        num_cell(f'D{idx}', oid, None),
        num_cell(f'E{idx}', detail_id, None),
    ]
    xml_rows.append(f'<row r="{idx}">'+''.join(refcells)+'</row>')
sheet2_xml=f'''<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">
<sheetPr><outlinePr summaryBelow="1" summaryRight="1"/><pageSetUpPr/></sheetPr>
<dimension ref="A1:E{len(details)+1}"/>
<sheetViews><sheetView showGridLines="0" workbookViewId="0"><pane ySplit="1" topLeftCell="A2" activePane="bottomLeft" state="frozen"/><selection pane="bottomLeft" activeCell="A1" sqref="A1"/></sheetView></sheetViews>
<sheetFormatPr baseColWidth="8" defaultRowHeight="15"/>
<cols>
<col width="20" customWidth="1" min="1" max="1"/>
<col width="26" customWidth="1" min="2" max="2"/>
<col width="20" customWidth="1" min="3" max="3"/>
<col hidden="1" width="18" customWidth="1" min="4" max="5"/>
</cols>
<sheetData>{''.join(xml_rows)}</sheetData>
<autoFilter ref="A1:C{len(details)+1}"/>
</worksheet>'''

# Modify workbook.xml, rels, content types
with zipfile.ZipFile(xlsx) as zin:
    wbxml=ET.fromstring(zin.read('xl/workbook.xml'))
    relxml=ET.fromstring(zin.read('xl/_rels/workbook.xml.rels'))
    ct=ET.fromstring(zin.read('[Content_Types].xml'))
    
    # namespaces, use explicit prefixes? preserve okay
    mainns='http://schemas.openxmlformats.org/spreadsheetml/2006/main'
    relns='http://schemas.openxmlformats.org/officeDocument/2006/relationships'
    pkgrel='http://schemas.openxmlformats.org/package/2006/relationships'
    # add sheet
    sheets=wbxml.find(f'{{{mainns}}}sheets')
    ET.register_namespace('', mainns)
    ET.register_namespace('r', relns)
    new_sheet=ET.Element(f'{{{mainns}}}sheet', {'name':'入库明细位置','sheetId':'2',f'{{{relns}}}id':'rId4'})
    sheets.append(new_sheet)
    # add relationship
    ET.register_namespace('', pkgrel)
    rels=relxml
    ET.SubElement(rels, f'{{{pkgrel}}}Relationship', {
        'Type':'http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet',
        'Target':'/xl/worksheets/sheet2.xml','Id':'rId4'
    })
    # add content type override
    ET.register_namespace('', 'http://schemas.openxmlformats.org/package/2006/content-types')
    ET.SubElement(ct, '{http://schemas.openxmlformats.org/package/2006/content-types}Override', {
        'PartName':'/xl/worksheets/sheet2.xml',
        'ContentType':'application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml'
    })
    wbxml_bytes=ET.tostring(wbxml, encoding='utf-8', xml_declaration=False)
    relxml_bytes=ET.tostring(relxml, encoding='utf-8', xml_declaration=False)
    ct_bytes=ET.tostring(ct, encoding='utf-8', xml_declaration=False)
    
    out='/mnt/data/completed_inbound_orders.xlsx'
    with zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED) as zout:
        for item in zin.infolist():
            data_bytes=zin.read(item.filename)
            if item.filename=='xl/workbook.xml':
                data_bytes=wbxml_bytes
            elif item.filename=='xl/_rels/workbook.xml.rels':
                data_bytes=relxml_bytes
            elif item.filename=='[Content_Types].xml':
                data_bytes=ct_bytes
            zout.writestr(item, data_bytes)
        zout.writestr('xl/worksheets/sheet2.xml', sheet2_xml.encode('utf-8'))
out, os.path.getsize(out)
