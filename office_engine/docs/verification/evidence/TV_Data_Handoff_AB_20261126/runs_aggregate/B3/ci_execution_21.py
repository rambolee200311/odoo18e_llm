# parse XML to inspect styles and columns for first rows
ns={'m':'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
rootxml=ET.fromstring(z.read('xl/worksheets/sheet1.xml'))
for row in rootxml.find('m:sheetData',ns)[:3]:
    print("row", row.attrib)
    for c in row:
        print(c.attrib, ET.tostring(c,encoding='unicode')[:200])
