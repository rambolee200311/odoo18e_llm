import zipfile, xml.etree.ElementTree as ET, re, os, json, datetime
zf=zipfile.ZipFile('/mnt/data/d021a8ba5ac3f2ee229951c96fe6d3dd-input.xlsx')
zf.namelist()[:20]
