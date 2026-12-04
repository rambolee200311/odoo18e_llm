for i,r in enumerate(data['roots']):
    fs=collections.Counter()
    for rec in r['root']['records']:
        fs.update(rec.get('fields',{}).keys())
    print(i,fs)
    # sample unique references containing service/test maybe
    refs=[rec['fields'] for rec in r['root']['records']]
    print(refs[:3])
