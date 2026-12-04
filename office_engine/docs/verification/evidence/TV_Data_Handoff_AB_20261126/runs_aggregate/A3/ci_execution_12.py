print(ds['relations'].keys())
for k,v in ds['relations'].items():
    print(k, type(v), v.keys() if isinstance(v,dict) else None)
    for kk,vv in v.items():
        print(" ",kk, type(vv), len(vv) if isinstance(vv,(list,dict)) else vv)
