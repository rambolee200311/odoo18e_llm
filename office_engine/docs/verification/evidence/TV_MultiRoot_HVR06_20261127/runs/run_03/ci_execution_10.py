for i,r in enumerate(data['roots']):
    root=r['root']
    print("ROOT",i, type(root), root.keys() if isinstance(root,dict) else None)
    for k,v in root.items():
        print(k, type(v), len(v) if isinstance(v,(list,dict)) else v)
        if isinstance(v,list) and v: print(v[0])
    print()
