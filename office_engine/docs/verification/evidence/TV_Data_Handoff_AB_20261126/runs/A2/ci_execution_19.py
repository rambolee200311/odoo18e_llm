import zipfile, xml.etree.ElementTree as ET, os, re, json, shutil, tempfile, pathlib, copy, datetime
xlsx='/mnt/data/d021a8ba5ac3f2ee229951c96fe6d3dd-input.xlsx'
with zipfile.ZipFile(xlsx) as z:
    names=z.namelist()
    print(names)
    for n in ['xl/workbook.xml','xl/_rels/workbook.xml.rels','xl/worksheets/sheet1.xml','xl/sharedStrings.xml','xl/styles.xml']:
        print('\n---',n)
        print(z.read(n)[:1000])
