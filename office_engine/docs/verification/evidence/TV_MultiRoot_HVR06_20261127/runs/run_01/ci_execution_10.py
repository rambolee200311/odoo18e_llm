def flatten_orders(root):
    out=[]
    for rec in root['records']:
        f=rec['fields']; date=f.get('date')
        for line in rec.get('relations',{}).get('order_lines',[]):
            lf=line['fields']
            # inbound product_items nested; outbound products direct
            pis=line.get('relations',{}).get('product_items')
            if pis is not None:
                for pi in pis:
                    pf=pi['fields']; prod=pi.get('relations',{}).get('products',{}).get('fields',{})
                    out.append((f, lf, pf, prod))
            else:
                prod=line.get('relations',{}).get('products',{}).get('fields',{})
                out.append((f, lf, None, prod))
    return out
ins=flatten_orders(data['roots'][0]['root'])
outs=flatten_orders(data['roots'][1]['root'])
len(ins),len(outs)
