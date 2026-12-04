import json, os, pprint, collections, re
j=json.load(open('/mnt/data/file-6Mru3FZPUpqnoHyYYEMtzB-dataset.json'))
type(j), (list(j.keys()) if isinstance(j,dict) else len(j))
