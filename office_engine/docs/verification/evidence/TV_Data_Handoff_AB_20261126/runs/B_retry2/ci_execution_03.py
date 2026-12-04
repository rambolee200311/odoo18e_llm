import json, os, openpyxl, pprint, re, pandas as pd
json_path='/mnt/data/file-BTesfKpCWiXSBfJXLCD4mq-dataset.json'
xlsx_path='/mnt/data/d021a8ba5ac3f2ee229951c96fe6d3dd-input.xlsx'
data=json.load(open(json_path, encoding='utf-8'))
type(data), (list(data)[:10] if isinstance(data, dict) else len(data))
