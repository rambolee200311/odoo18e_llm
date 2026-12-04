import json, os, openpyxl, pprint, zipfile, re, pandas as pd
json_path='/mnt/data/file-3x3uQxC4FZad7iWBPNsuPn-dataset.json'
data=json.load(open(json_path,encoding='utf-8'))
type(data), (list(data)[:3] if isinstance(data,list) else data.keys())
