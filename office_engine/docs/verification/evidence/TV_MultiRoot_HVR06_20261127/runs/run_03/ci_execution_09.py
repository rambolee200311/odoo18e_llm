print(data['schema_version'])
print(len(data['roots']))
for i,r in enumerate(data['roots']):
    print(i, r.keys())
    print(str(r)[:500])
