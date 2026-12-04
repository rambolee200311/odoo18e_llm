import zipfile, xml.etree.ElementTree as ET, json, re, os, shutil, tempfile, collections, pprint, pathlib, io
xlsx='/mnt/data/d021a8ba5ac3f2ee229951c96fe6d3dd-input.xlsx'
zf=zipfile.ZipFile(xlsx)
zf.namelist()[:20]
