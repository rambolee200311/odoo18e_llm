for p in prod_names:
    if any(k in ((p[0] or '')+(p[1] or '')).lower() for k in ['sv','test','service','demo','sample']):
        print(p)
