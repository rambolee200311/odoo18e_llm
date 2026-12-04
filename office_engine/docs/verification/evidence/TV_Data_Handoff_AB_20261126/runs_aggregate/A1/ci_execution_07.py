import json, os, pprint, re, itertools, collections, math
data=json.load(open('/mnt/data/file-4D9S8PokUfJmwq5ZkVC1mU-dataset.json'))
type(data), (list(data)[:10] if isinstance(data, dict) else len(data))
