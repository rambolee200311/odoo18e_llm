cols=sheetxml.find('a:cols',ns)
print(ET.tostring(cols,encoding='unicode') if cols is not None else None)
