print(type(ds['root']), ds['root'].keys() if isinstance(ds['root'],dict) else None)
print("relations type",type(ds['relations']), len(ds['relations']))
print("tables", len(ds['tables']))
for t in ds['tables']:
    print(t.keys(), {k:(type(v).__name__, len(v) if isinstance(v,(list,dict)) else v) for k,v in t.items() if k in ('name','id','rows','columns','table_name','model')})
