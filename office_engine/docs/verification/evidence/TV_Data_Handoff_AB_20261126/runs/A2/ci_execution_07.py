import json, os, re, pprint, collections, itertools, math, statistics
jpath='/mnt/data/file-6EQLzBxRRbWF2YemS9EU7f-dataset.json'
with open(jpath,'r',encoding='utf-8') as f:
    data=json.load(f)
type(data), (list(data)[:2] if isinstance(data,list) else data.keys())
