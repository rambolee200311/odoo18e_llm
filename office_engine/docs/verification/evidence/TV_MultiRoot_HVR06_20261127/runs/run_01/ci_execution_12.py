for kw in ['service','test','测试','服务','Service','Test']:
    hits=[p for p in prod_names if kw.lower() in (p[1] or '').lower() or kw.lower() in (p[0] or '').lower()]
    print(kw,hits)
