import re, collections
for i,r in enumerate(data['roots']):
    vals=[]
    for rec in r['root']['records']:
        vals.append(rec['fields'])
        for line in rec['relations'].get('order_lines',[]):
            vals.append(line['fields'])
            for pi in line['relations'].get('product_items',[]) if 'product_items' in line['relations'] else []:
                vals.append(pi['fields'])
                p=pi['relations'].get('products')
                if p: vals.append(p['fields'])
            p=line['relations'].get('products')
            if p: vals.append(p['fields'])
    print(i, [v for v in vals if any(re.search('service|test|测试|服务', str(x), re.I) for x in v.values())][:10])
