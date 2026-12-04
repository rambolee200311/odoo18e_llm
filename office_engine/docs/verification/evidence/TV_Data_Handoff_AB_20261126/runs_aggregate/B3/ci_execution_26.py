def extract_cells(xmlbytes, cols='ABCDEFG'):
    rt=ET.fromstring(xmlbytes)
    out={}
    for row in rt.find(q('sheetData')):
        r=int(row.attrib['r'])
        for c in row:
            ref=c.attrib['r']
            col=re.match(r'([A-Z]+)',ref).group(1)
            if col not in cols: continue
            t=c.attrib.get('t')
            if t=='inlineStr':
                tn=c.find(q('is')+'/'+q('t'))
                val=tn.text if tn is not None else ''
            else:
                vn=c.find(q('v'))
                val=vn.text if vn is not None else None
            out[(r,col)]=(val,c.attrib.get('s'),t)
    return out
orig_cells=extract_cells(z.read('xl/worksheets/sheet1.xml'))
with zipfile.ZipFile(out) as zz:
    new_sheet=zz.read('xl/worksheets/sheet1.xml')
new_cells=extract_cells(new_sheet)
print("orig",len(orig_cells),"new",len(new_cells))
print("unchanged", all(orig_cells.get(k)==new_cells.get(k) for k in orig_cells))
# H values check
rt=ET.fromstring(new_sheet)
hvals={}
for row in rt.find(q('sheetData')):
    r=int(row.attrib['r'])
    for c in row:
        if c.attrib['r'].startswith('H'):
            tn=c.find(q('is')+'/'+q('t'))
            hvals[r]=tn.text if tn is not None else ''
print(hvals.get(1), len(hvals), hvals.get(2), hvals.get(7), hvals.get(181))
