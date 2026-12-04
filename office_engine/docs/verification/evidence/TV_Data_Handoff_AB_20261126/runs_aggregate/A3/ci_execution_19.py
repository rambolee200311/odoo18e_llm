ns={'a':'http://schemas.openxmlformats.org/spreadsheetml/2006/main','r':'http://schemas.openxmlformats.org/officeDocument/2006/relationships'}
wbxml=ET.fromstring(zf.read('xl/workbook.xml'))
for s in wbxml.find('a:sheets',ns):
    print(s.attrib)
sheetxml=ET.fromstring(zf.read('xl/worksheets/sheet1.xml'))
dim=sheetxml.find('a:dimension',ns)
print(dim.attrib)
rows=sheetxml.find('a:sheetData',ns)
for row in list(rows)[:3]:
    print(row.attrib)
    for c in row:
        print(c.attrib, c.find('a:v',ns).text if c.find('a:v',ns) is not None else None, c.find('a:is/a:t',ns).text if c.find('a:is/a:t',ns) is not None else None)
