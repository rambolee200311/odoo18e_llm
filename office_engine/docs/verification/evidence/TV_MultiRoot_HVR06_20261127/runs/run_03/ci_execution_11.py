for i,r in enumerate(data['roots']):
    recs=r['root']['records']
    dates=sorted(set(x['fields'].get('date') for x in recs))
    print(i, len(recs), dates[:3], dates[-3:], len(dates))
    print("sample refs", [x['fields'].get('reference') for x in recs[:10]])
    print("models", r['root']['model'])
