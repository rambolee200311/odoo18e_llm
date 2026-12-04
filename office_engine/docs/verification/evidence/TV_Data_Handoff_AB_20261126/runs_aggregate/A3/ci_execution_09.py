ds=data['dataset']
print(ds['root'])
print(ds['relations'][:5] if isinstance(ds['relations'],list) else ds['relations'])
print(ds['tables'].keys())
