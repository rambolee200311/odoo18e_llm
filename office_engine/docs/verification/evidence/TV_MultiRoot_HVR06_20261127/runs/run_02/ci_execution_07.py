import json, os, pprint, re, collections, datetime
path='/mnt/data/file-6DByMRhWqKA6NYqHckC3XR-dataset.json'
with open(path,encoding='utf-8') as f:
    data=json.load(f)
type(data), (list(data) if isinstance(data,dict) else len(data))
