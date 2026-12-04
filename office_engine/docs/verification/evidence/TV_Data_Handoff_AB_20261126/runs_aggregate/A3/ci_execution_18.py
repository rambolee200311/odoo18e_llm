import zipfile, xml.etree.ElementTree as ET, re, os, json, copy, io, collections, math
xlsx='/mnt/data/d021a8ba5ac3f2ee229951c96fe6d3dd-input.xlsx'
zf=zipfile.ZipFile(xlsx)
zf.namelist()[:20], [n for n in zf.namelist() if 'sheet' in n]
