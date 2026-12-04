for k,v in data.items():
    print(k, type(v), (list(v.keys())[:10] if isinstance(v,dict) else len(v) if isinstance(v,list) else str(v)[:100]))
