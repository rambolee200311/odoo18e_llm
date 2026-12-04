prod_names=sorted(set((x[3].get('default_code'),x[3].get('name')) for x in ins+outs))
len(prod_names), prod_names[:20]
