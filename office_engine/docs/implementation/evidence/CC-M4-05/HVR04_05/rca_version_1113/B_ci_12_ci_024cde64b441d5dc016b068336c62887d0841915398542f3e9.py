import zipfile, re, os, xml.etree.ElementTree as ET, json, shutil, tempfile, pathlib, collections
xlsx='/mnt/data/cdcdfdd441249e7a780827e014a6085c-input.xlsx'
z=zipfile.ZipFile(xlsx)
z.namelist()
