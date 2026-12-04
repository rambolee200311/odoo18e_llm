from datetime import datetime
start=datetime(2026,6,1); end=datetime(2026,9,30)
in_rows=[]; out_rows=[]; in_orders=collections.Counter(); out_orders=collections.Counter()
for rec in data['roots'][0]['root']['records']:
    f=rec['fields']; d=datetime.fromisoformat(f['date'])
    if start<=d<=end:
        in_orders[f['date'][:7]]+=1
        for line in rec['relations']['order_lines']:
            for pi in line['relations'].get('product_items',[]):
                pf=pi['relations']['products']['fields']
                in_rows.append([f['billno'], f['reference'], datetime.fromisoformat(f['date']), pf['default_code'], pf['name'], pi['fields']['quantity']])
for rec in data['roots'][1]['root']['records']:
    f=rec['fields']; d=datetime.fromisoformat(f['date'])
    if start<=d<=end:
        out_orders[f['date'][:7]]+=1
        for line in rec['relations']['order_lines']:
            pf=line['relations']['products']['fields']
            out_rows.append([f['billno'], f['reference'], datetime.fromisoformat(f['date']), pf['default_code'], pf['name'], line['fields']['quantity']])
len(in_rows),len(out_rows),in_orders,out_orders
