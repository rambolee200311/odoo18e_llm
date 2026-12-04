root=data['dataset']['root']
type(root), root.keys(), {k:(type(v), len(v) if isinstance(v,(list,dict)) else v) for k,v in root.items()}
