print(data['schema_version'])
print(type(data['roots']), len(data['roots']))
for i,r in enumerate(data['roots']):
    print(i, type(r), r.keys() if isinstance(r,dict) else None)
    print(str(r)[:500])
