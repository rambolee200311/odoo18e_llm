prods=set()
for r in data['roots']:
 for rec in r['root']['records']:
  for line in rec['relations']['order_lines']:
   rel=line['relations']
   p=(rel.get('product_items') or [rel.get('products')])[0]
   pr=p['relations'].get('products') if 'relations' in p else p
   if pr: prods.add((pr['fields'].get('default_code'),pr['fields'].get('name')))
print(len(prods))
for p in sorted(prods)[:20]: print(p)
print("matches", [p for p in prods if re.search('service|test|服务|测试',str(p),re.I)])
