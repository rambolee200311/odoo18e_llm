from xml.sax.saxutils import escape
# Build explicit map by record_id
locmap = {str(k): '、'.join(v) if v else '' for k,v in m.items()}

# Parse rows to identify record ids
sheet_text = z.read('xl/worksheets/sheet1.xml').decode('utf-8')
rootxml = ET.fromstring(sheet_text)
ns_uri='http://schemas.openxmlformats.org/spreadsheetml/2006/main'
def q(tag): return f'{{{ns_uri}}}{tag}'
row_map={}
for row in rootxml.find(q('sheetData')):
    rnum=int(row.attrib['r'])
    vals={}
    for c in row:
        ref=c.attrib['r']
        col=re.match(r'([A-Z]+)', ref).group(1)
        if col=='E':
            if c.attrib.get('t')=='inlineStr':
                t=c.find(q('is')+'/'+q('t'))
                vals['E']=t.text if t is not None else ''
            else:
                v=c.find(q('v'))
                vals['E']=v.text if v is not None else ''
    row_map[rnum]=vals.get('E','')
print(len(row_map), row_map[2], locmap[row_map[2]], row_map[226])
