for i,r in enumerate(data['roots']):
    uniq={}
    for rec in r['root']['records']:
        for line in rec['relations'].get('order_lines',[]):
            if i==0:
                for pi in line['relations'].get('product_items',[]):
                    p=pi['relations'].get('products')
                    if p: uniq[p['fields']['default_code']]=p['fields']['name']
            else:
                p=line['relations'].get('products')
                if p: uniq[p['fields']['default_code']]=p['fields']['name']
    print('root',i)
    for k,v in sorted(uniq.items())[:20]: print(k,v)
    print('nonHOYMILES',[(k,v) for k,v in uniq.items() if 'HOYMILES' not in v.upper()][:20])
