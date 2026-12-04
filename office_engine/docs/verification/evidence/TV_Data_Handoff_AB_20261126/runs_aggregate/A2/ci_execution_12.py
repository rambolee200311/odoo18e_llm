rels=data['dataset']['relations']
type(rels), rels.keys(), {k:(v.keys() if isinstance(v,dict) else type(v)) for k,v in rels.items()}
