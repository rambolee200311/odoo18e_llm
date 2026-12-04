sheet_mod=sheet_mod.replace('autoFilter ref="A1:G226"', 'autoFilter ref="A1:H226"', 1)
wbxml=z.read('xl/workbook.xml').decode('utf-8')
wbxml=wbxml.replace("$A$1:$G$226","$A$1:$H$226",1)

with zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED) as zout:
    for item in z.infolist():
        data_bytes=z.read(item.filename)
        if item.filename=='xl/worksheets/sheet1.xml':
            data_bytes=sheet_mod.encode('utf-8')
        elif item.filename=='xl/workbook.xml':
            data_bytes=wbxml.encode('utf-8')
        zout.writestr(item, data_bytes)
print(os.path.getsize(out))
