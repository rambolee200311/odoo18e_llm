with zipfile.ZipFile('/mnt/data/completed_workbook.xlsx') as z:
    root=ET.fromstring(z.read('xl/worksheets/sheet1.xml'))
    ns={'m':'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
    rows=root.findall('.//m:sheetData/m:row',ns)
    print(len(rows), rows[0].attrib, rows[-1].attrib)
    print(z.read('xl/workbook.xml').decode())
    print('hidden col:', b'hidden="1"' in z.read('xl/worksheets/sheet1.xml'))
