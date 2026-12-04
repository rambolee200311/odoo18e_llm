import json, os, openpyxl, pprint, re, collections, datetime
json_path='/mnt/data/file-EaW5froUurr1QspgahcZL3-dataset.json'
data=json.load(open(json_path))
type(data), (list(data)[:10] if isinstance(data, dict) else len(data))
