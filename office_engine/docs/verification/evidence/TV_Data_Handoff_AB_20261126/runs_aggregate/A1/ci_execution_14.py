rel=ds['relations']['move_lines']
rel.keys(), {k:(type(v), len(v) if hasattr(v,'__len__') else None) for k,v in rel.items() if k!='records'}
