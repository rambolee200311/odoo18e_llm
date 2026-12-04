import json
u=env(user=2); out={'db':env.cr.dbname,'uid':2,'product_models':[],'projects':[],'customer_product_candidates':{},'pack_stats':{}}
for mn in sorted(u.registry.models):
 if 'product' in mn.lower() and (mn.startswith('world.depot') or mn in ['product.template','product.product','product.supplierinfo']):
  m=u[mn]
  try: access=u['ir.model.access'].check(mn,'read',raise_exception=False)
  except Exception: access=False
  out['product_models'].append({'model':mn,'description':m._description,'access':access,'fields':[n for n in m._fields if any(k in n.lower() for k in ['owner','partner','customer','project','product','code','name','active','category','uom','barcode','weight','volume','hs'])]})
for p in u['res.partner'].browse([36,118,1487,44,1097]):
 if not p.exists():continue
 ps=u['project.project'].search(['|',('owner','=',p.id),('partner_id','=',p.id)])
 out['projects'].append({'customer':p.display_name,'projects':[{'id':x.id,'name':x.display_name,'owner':x.owner.display_name if 'owner' in x._fields and x.owner else None,'partner':x.partner_id.display_name if x.partner_id else None,'product_templates':len(u['product.template'].search([('project_id','=',x.id),('active','=',True)])),'product_variants':len(u['product.product'].search([('project_id','=',x.id),('active','=',True)])) if 'project_id' in u['product.product']._fields else None} for x in ps]})
# Define candidate universe by products used by confirmed normal orders for a customer; this is an Oracle sample definition, not passed to agent.
for pid in [36,118,1487,44,1097]:
 partner=u['res.partner'].browse(pid); ids=set()
 for mn,df in [('world.depot.inbound.order','date'),('world.depot.outbound.order','date')]:
  orders=u[mn].search([('owner','=',pid),('state','=','confirm'),('type','=','inbound' if 'inbound' in mn else 'outbound')])
  line_field='inbound_order_product_ids' if 'inbound' in mn else 'outbound_order_product_ids'
  for order in orders:
   for line in order[line_field]:
    if line.product_id and line.product_id.active:ids.add(line.product_id.id)
 products=u['product.product'].browse(sorted(ids))
 out['customer_product_candidates'][str(pid)]={'customer':partner.display_name,'active_order_product_count':len(products),'products':products.read(['id','name','default_code','categ_id','uom_id','barcode','weight','volume','hs_code'])}
# pack products with actual child rows
packs=u['world.depot.outbound.order.pack.info'].search([('pack_product_ids','!=',False)],limit=100)
out['pack_stats']={'total_packs':u['world.depot.outbound.order.pack.info'].search_count([]),'packs_with_products':u['world.depot.outbound.order.pack.info'].search_count([('pack_product_ids','!=',False)]),'sample':[{'id':p.id,'order':p.outbound_order_id.billno,'owner':p.outbound_order_id.owner.display_name,'product_lines':len(p.pack_product_ids),'gross':p.gross_weight,'volume':p.volume} for p in packs]}
json.dump(out,open('office_engine/docs/verification/evidence/PVT_20261203/preflight_products.json','w'),ensure_ascii=False,indent=2,default=str)
print(json.dumps({k:v for k,v in out.items() if k!='customer_product_candidates'},ensure_ascii=False,indent=2,default=str))
print('customers candidate sizes',{k:{'customer':v['customer'],'count':v['active_order_product_count']} for k,v in out['customer_product_candidates'].items()})
