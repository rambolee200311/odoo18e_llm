print(data['dataset']['root'])
print(data['dataset']['tables'].keys())
for k,v in data['dataset']['tables'].items():
    print(k, type(v), (v.keys() if isinstance(v,dict) else len(v)))
    pprint.pp(v if isinstance(v,dict) else v[:1])
