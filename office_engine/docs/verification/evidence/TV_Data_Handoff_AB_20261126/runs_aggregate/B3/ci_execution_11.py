root=data['root']
print(root.keys())
for k,v in root.items():
    print(k, type(v), len(v) if hasattr(v,'__len__') else None)
