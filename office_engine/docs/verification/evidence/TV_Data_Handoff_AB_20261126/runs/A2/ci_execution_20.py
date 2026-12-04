NS={'m':'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
def cell_value(c):
    t=c.get('t')
    if t=='inlineStr':
        return ''.join(c.itertext())
    v=c.find('m:v',NS)
    return v.text if v is not None else ''
with zipfile.ZipFile(xlsx) as z:
    root=ET.fromstring(z.read('xl/worksheets/sheet1.xml'))
    for row in root.find('m:sheetData',NS).findall('m:row',NS)[:5]:
        print(row.attrib['r'], [(c.attrib['r'], c.attrib.get('t'), cell_value(c)) for c in row.findall('m:c',NS)])
