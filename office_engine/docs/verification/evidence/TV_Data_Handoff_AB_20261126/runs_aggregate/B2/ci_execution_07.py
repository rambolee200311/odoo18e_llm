import json, os, pprint
j=json.load(open('/mnt/data/file-MQvScyJyaWcMUBDWXBnfsx-dataset.json'))
type(j), (list(j)[:10] if isinstance(j,dict) else len(j))
