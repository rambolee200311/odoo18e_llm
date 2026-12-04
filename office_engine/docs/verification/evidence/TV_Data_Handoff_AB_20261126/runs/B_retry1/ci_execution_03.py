import json, openpyxl, os, pprint, re
json_path='/mnt/data/file-AgV5QDHk2bzDbLpyxkoYnL-dataset.json'
xlsx_path='/mnt/data/d021a8ba5ac3f2ee229951c96fe6d3dd-input.xlsx'
with open(json_path, encoding='utf-8') as f:
    data=json.load(f)
type(data), (list(data)[:10] if isinstance(data,dict) else len(data))
