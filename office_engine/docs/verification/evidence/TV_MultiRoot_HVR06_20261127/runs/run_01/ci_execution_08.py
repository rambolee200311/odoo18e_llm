print(data['schema_version'])
print(len(data['roots']))
for i,r in enumerate(data['roots']):
    print("ROOT",i, r.keys())
    print(json.dumps(r,ensure_ascii=False)[:1000])
