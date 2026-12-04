import json, os, pprint, re, datetime, math
path='/mnt/data/file-7qFakzgREJyWp6EPXMVUw2-dataset.json'
data=json.load(open(path, encoding='utf-8'))
type(data), (list(data.keys()) if isinstance(data,dict) else len(data))
