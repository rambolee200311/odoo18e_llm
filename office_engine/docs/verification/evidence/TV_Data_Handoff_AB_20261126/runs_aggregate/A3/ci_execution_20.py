table=ET.fromstring(zf.read('xl/tables/table1.xml'))
print(table.attrib)
print(ET.tostring(table,encoding='unicode')[:1000])
