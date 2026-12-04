for i,r in enumerate(data['roots']):
    recs=r['root']['records']
    print(i, sum(1 for x in recs if not x['relations'].get('order_lines')), sum(1 for x in recs if x['relations'].get('order_lines')))
    dates=collections.Counter(x['fields']['date'][:7] for x in recs)
    print(dates)
