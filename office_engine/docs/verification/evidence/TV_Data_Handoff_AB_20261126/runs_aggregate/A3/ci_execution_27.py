zf2=zipfile.ZipFile(out)
s2=ET.fromstring(zf2.read('xl/worksheets/sheet1.xml'))
dim2=s2.find(f'{{{MAIN}}}dimension').get('ref')
rows2=s2.find(f'{{{MAIN}}}sheetData')
len(list(rows2)), dim2, [cell_text(c) for c in list(rows2)[0]][:8], [c.get('r') for c in list(rows2)[0]]
