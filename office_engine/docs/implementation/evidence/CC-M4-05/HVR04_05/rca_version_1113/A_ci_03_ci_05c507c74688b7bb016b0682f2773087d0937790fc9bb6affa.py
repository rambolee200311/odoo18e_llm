import json, hashlib, os, pprint, re, datetime
jp='/mnt/data/file-BUEdnQN6kwaGHoi8xy5ykF-dataset.json'
b=open(jp,'rb').read()
print(hashlib.sha256(b).hexdigest(), len(b))
data=json.loads(b)
print(type(data), data.keys() if isinstance(data,dict) else None)
pprint.pp(data if not isinstance(data,dict) else {k:(type(v).__name__, (len(v) if hasattr(v,'__len__') else None)) for k,v in data.items()})
