pprint.pp(data['provider_projection'].keys())
for k,v in data['provider_projection'].items():
    print(k, type(v), len(v) if hasattr(v,'__len__') else None)
