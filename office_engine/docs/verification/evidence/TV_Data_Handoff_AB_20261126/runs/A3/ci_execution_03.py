import json, os, openpyxl, pprint, textwrap, zipfile, re, pandas as pd
json_path='/mnt/data/file-Q9U8pZRs6W3CaUWo7BiQvS-dataset.json'
with open(json_path,'r',encoding='utf-8') as f:
    data=json.load(f)
type(data), (list(data)[:3] if isinstance(data,dict) else len(data))
