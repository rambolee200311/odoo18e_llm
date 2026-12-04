import zipfile, re, xml.etree.ElementTree as ET, os, shutil, tempfile, json, copy
path='/mnt/data/d021a8ba5ac3f2ee229951c96fe6d3dd-input.xlsx'
z=zipfile.ZipFile(path)
print(z.namelist()[:20])
print(z.read('xl/workbook.xml')[:500])
