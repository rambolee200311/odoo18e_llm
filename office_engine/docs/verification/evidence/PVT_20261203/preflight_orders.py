import json
u=env(user=2); out={'order_samples':[],'products':{}}
for oid in [3298,3308,3306]:
 r=u['world.depot.outbound.order'].browse(oid).exists();
 if not r: continue
 out['order_samples'].append({'id':r.id,'billno':r.billno,'reference':r.reference,'date':r.date,'owner':r.owner.display_name,'state':r.state,'type':r.type,'lines':[{'id':l.id,'product':l.product_id.display_name,'product_code':l.product_id.default_code,'qty':l.quantity,'package':l.package_id.display_name if l.package_id else None,'pack_no':l.pallet_no,'dimensions':l.pallet_dimensions,'gross_weight':l.gross_weight} for l in r.outbound_order_product_ids],'packs':[{'id':p.id,'number':p.pack_number,'owner':p.pack_owner,'gross':p.gross_weight,'net':p.net_weight,'tare':p.tare_weight,'volume':p.volume,'product_description':p.product_description,'children':[{'id':c.id,'product':c.product_id.display_name,'qty':c.quantity,'weight':c.weight,'total_weight':c.total_weight} for c in p.pack_product_ids]} for p in r.outbound_order_pack_ids]})
# Customer scope by all related order lines + stock inventory for selected PVT-01, no records modified.
for pid in [36]:
 partner=u['res.partner'].browse(pid); products={}
 for mn,linefield in [('world.depot.inbound.order','inbound_order_product_ids'),('world.depot.outbound.order','outbound_order_product_ids')]:
  orders=u[mn].search([('owner','=',pid)])
  for order in orders:
   for line in order[linefield]:
    if line.product_id and line.product_id.active: products[line.product_id.id]=line.product_id
 quants=u['stock.quant'].search([('owner_id','=',pid),('quantity','>',0)])
 for q in quants:
  if q.product_id and q.product_id.active: products[q.product_id.id]=q.product_id
 out['products'][str(pid)]={'customer':partner.display_name,'count':len(products),'rows':[{'id':p.id,'code':p.default_code or '', 'name':p.name or '', 'category':p.categ_id.display_name if p.categ_id else '', 'uom':p.uom_id.display_name if p.uom_id else '', 'barcode':p.barcode or '', 'weight':p.weight or 0.0, 'volume':p.volume or 0.0,'hs_code':p.hs_code or ''} for p in sorted(products.values(),key=lambda p:(p.default_code or '',p.id))]}
json.dump(out,open('office_engine/docs/verification/evidence/PVT_20261203/preflight_orders.json','w'),ensure_ascii=False,indent=2,default=str)
print(json.dumps({'order_samples':out['order_samples'],'product_count':out['products']['36']['count'],'product_sample':out['products']['36']['rows'][:5]},ensure_ascii=False,indent=2,default=str))
