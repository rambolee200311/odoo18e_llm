for k,v in data['dataset'].items():
    print(k, type(v), (len(v) if hasattr(v,'__len__') else ''))
