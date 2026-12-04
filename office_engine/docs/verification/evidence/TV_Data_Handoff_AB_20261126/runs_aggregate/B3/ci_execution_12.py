for rec in root['records'][:3]:
    print(rec['record_id'], rec.keys())
    print(rec.get('fields'))
    print(rec.get('relations',{}).keys())
    print({k: (type(v).__name__, len(v) if isinstance(v,list) else v.keys() if isinstance(v,dict) else v) for k,v in rec.get('relations',{}).items()})
