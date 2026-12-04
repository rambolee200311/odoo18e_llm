print(data.keys())
for k,v in data.items():
    print(k, type(v), len(v) if hasattr(v,'__len__') else None)
