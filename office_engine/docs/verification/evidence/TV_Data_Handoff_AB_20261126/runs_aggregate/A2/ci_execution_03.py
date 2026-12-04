import json, os, openpyxl, pprint, re, statistics, math
json_path='/mnt/data/file-H9Gf4VaXeKejRAN5WkwQF2-dataset.json'
data=json.load(open(json_path, encoding='utf-8'))
type(data), (list(data)[:3] if isinstance(data,list) else list(data.keys())[:20])
