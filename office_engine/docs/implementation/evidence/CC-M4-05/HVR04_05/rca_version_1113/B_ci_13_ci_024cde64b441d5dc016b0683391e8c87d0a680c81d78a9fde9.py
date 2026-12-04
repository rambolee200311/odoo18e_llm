for n in ['xl/workbook.xml','xl/worksheets/sheet1.xml','[Content_Types].xml']:
 print(n, z.read(n).decode()[:2000])
