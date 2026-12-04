# parse shared? none likely inlineStr
root=ET.fromstring(zf.read('xl/worksheets/sheet1.xml'))
ns={'a':'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
rows=[]
for row in root.find('a:sheetData',ns):
    vals=[]
    for c in row:
        t=c.attrib.get('t')
        v=c.find('a:v',ns)
        isel=c.find('a:is',ns)
        if t=='inlineStr':
            txt=''.join(x.text or '' for x in isel.iter() if x.tag.endswith('t')) if isel is not None else ''
        else: txt=v.text if v is not None else ''
        vals.append(txt)
    rows.append(vals)
rows[:3], len(rows)
