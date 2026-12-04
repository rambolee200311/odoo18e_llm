import json, os, pprint, itertools
data=json.load(open('/mnt/data/file-1XWiw9WZLKfyvJWqxXKe7V-dataset.json'))
type(data), (list(data.keys()) if isinstance(data,dict) else len(data))
