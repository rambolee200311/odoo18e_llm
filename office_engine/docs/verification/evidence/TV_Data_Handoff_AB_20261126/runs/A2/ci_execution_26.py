# verification via XML
with zipfile.ZipFile(out) as z:
    print(z.namelist()[-3:])
    wbv=ET.fromstring(z.read('xl/workbook.xml'))
    print([(s.attrib['name'],s.attrib['sheetId']) for s in wbv.find(f'{{{NS["m"]}}}sheets')])
    s2=ET.fromstring(z.read('xl/worksheets/sheet2.xml'))
    print(s2.find(f'{{{NS["m"]}}}dimension').attrib)
    rows2=s2.find(f'{{{NS["m"]}}}sheetData').findall(f'{{{NS["m"]}}}row')
    print(len(rows2), [cell_value(c) for c in rows2[0].findall(f'{{{NS["m"]}}}c')])
    print([cell_value(c) for c in rows2[1].findall(f'{{{NS["m"]}}}c')])
    cols=s2.find(f'{{{NS["m"]}}}cols')
    print([c.attrib for c in cols])
    # compare original sheet1
    with zipfile.ZipFile(xlsx) as zo:
        print(z.read('xl/worksheets/sheet1.xml') == zo.read('xl/worksheets/sheet1.xml'))
