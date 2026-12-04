# collect unique product names/codes and references
for i,r in enumerate(data['roots']):
    names=[]
    for rec in r['root']['records']:
        for line in rec['relations'].get('order_lines',[]):
            for pi in line['relations'].get('product_items', [line]): # inbound
                p=pi['relations'].get('products')
                if p: names.append(p['fields'])
            # outbound products direct
            p=line['relations'].get('products')
            if p: names.append(p['fields'])
    # dedupe
    uniq={(x.get('default_code'),x.get('name')) for x in names}
    print(i,len(names),len(uniq))
    print([x for x in uniq if any(k in (x[0] or '')+(x[1] or '') for k in ['TEST','Test','test','服务','service','Service'])][:20])
