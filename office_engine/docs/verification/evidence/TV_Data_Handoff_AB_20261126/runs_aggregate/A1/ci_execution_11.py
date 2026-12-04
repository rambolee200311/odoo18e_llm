for t in ds['tables']:
    print(t['name'], t['source'], len(t.get('rows',[])), t['columns'][:10])
print('relations', len(ds['relations']))
pprint.pp(ds['relations'][:3])
