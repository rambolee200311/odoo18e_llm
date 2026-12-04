# verify each H equals map based on E, and 225 data rows
rt=ET.fromstring(new_sheet)
rows=list(rt.find(q('sheetData')))
assert len(rows)==226
errors=[]
h_by_row={}
for row in rows[1:]:
    r=int(row.attrib['r'])
    e=None; h=None
    for c in row:
        if c.attrib['r'].startswith('E'):
            v=c.find(q('v')); e=v.text if v is not None else ''
        if c.attrib['r'].startswith('H'):
            t=c.find(q('is')+'/'+q('t')); h=t.text if t is not None else ''
    expected=locmap.get(e,'')
    if h is None: h=''
    h_by_row[r]=h
    if h!=expected: errors.append((r,e,h,expected))
print('errors',len(errors),'blank',sum(v=='' for v in h_by_row.values()),'nonblank',sum(v!='' for v in h_by_row.values()))
