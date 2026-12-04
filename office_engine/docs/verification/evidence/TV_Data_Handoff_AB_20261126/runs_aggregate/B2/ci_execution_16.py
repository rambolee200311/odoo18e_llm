ns={'main':'http://schemas.openxmlformats.org/spreadsheetml/2006/main','r':'http://schemas.openxmlformats.org/officeDocument/2006/relationships'}
wbxml=ET.fromstring(zf.read('xl/workbook.xml'))
for s in wbxml.find('main:sheets',ns):
    print(s.attrib)
sheetxml=ET.fromstring(zf.read('xl/worksheets/sheet1.xml'))
print(sheetxml.find('main:dimension',ns).attrib)
# print first rows/cells
for row in sheetxml.find('main:sheetData',ns)[:3]:
    print(row.attrib)
    for c in row:
        print(c.attrib, ''.join(c.itertext()))
