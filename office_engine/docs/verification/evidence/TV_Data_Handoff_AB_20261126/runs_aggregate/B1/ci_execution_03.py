import json, os, pandas as pd, openpyxl, pprint, re
json_path='/mnt/data/file-BFtQS7HgC8iWiCkQVTL9Up-dataset.json'
data=json.load(open(json_path, encoding='utf-8'))
type(data), (list(data) if isinstance(data, dict) else len(data))
