import json
u=env(user=2); out={'db':env.cr.dbname,'uid':2,'samples':{}}
# Choose representative known business parties and project-linked products, all through normal ORM.
for pid in [118,36,43,1487,44,1097,3]:
 p=u['res.partner'].browse(pid).exists()
 if not p: continue
 x={'name':p.display_name,'project_products':[],'quant_summary':{},'stock_moves':{},'inbound_orders':{},'outbound_orders':{}}
 projects=u['project.project'].search([('partner_id','=',pid)])
 for pr in projects[:20]:
  pts=u['product.template'].search([('project_id','=',pr.id),('active','=',True)])
  x['project_products'].append({'project':pr.display_name,'project_id':pr.id,'product_template_count':len(pts),'sample':pts[:5].read(['name','default_code','type','categ_id','uom_id','barcode','weight','volume','hs_code'])})
 qs=u['stock.quant'].search([('owner_id','=',pid),('quantity','>',0)])
 x['quant_summary']={'rows':len(qs),'packages':len(qs.mapped('package_id')),'products':len(qs.mapped('product_id')),'lots':len(qs.mapped('lot_id'))}
 ml=u['stock.move.line'].search([('owner_id','=',pid),('state','=','done')])
 x['stock_moves']={'done_rows':len(ml),'dates_first':[(z.date,z.product_id.display_name,z.quantity,z.location_id.complete_name,z.package_id.name) for z in ml.sorted('date')[:2]],'dates_last':[(z.date,z.product_id.display_name,z.quantity,z.location_id.complete_name,z.package_id.name) for z in ml.sorted('date',reverse=True)[:2]]}
 for mn,df in [('world.depot.inbound.order','date'),('world.depot.outbound.order','date')]:
  m=u[mn]
  rs=m.search([('owner','=',pid),(df,'>=','2026-06-01'),(df,'<','2026-10-01')],order=f'{df},id')
  confirmed=rs.filtered(lambda r:r.state=='confirm' and r.type in ('inbound','outbound'))
  x['inbound_orders' if 'inbound' in mn else 'outbound_orders']={'all':len(rs),'confirmed_normal':len(confirmed),'sample':confirmed[:2].read(['billno','reference',df,'owner','project','state','type'])}
 out['samples'][str(pid)]=x
# Outbound order with packing details and CMR source order.
for oid in [3298,3308,3306]:
 r=u['world.depot.outbound.order'].browse(oid).exists()
 if r:
  out.setdefault('outbound_samples',[]).append({'id':oid,'billno':r.billno,'owner':r.owner.display_name,'project':r.project.display_name,'date':r.date,'state':r.state,'type':r.type,'ref':r.reference,'line_count':len(r.outbound_order_product_ids),'pack_count':len(r.outbound_order_pack_ids),'packs':[{'name':p.pack_number,'gross':p.gross_weight,'net':p.net_weight,'volume':p.volume,'lines':[{'product':l.product_id.display_name,'qty':l.quantity,'weight':l.weight,'total_weight':l.total_weight} for l in p.pack_product_ids]} for p in r.outbound_order_pack_ids]})
# Verify CMR template path and digest only.
import pathlib,hashlib
p=pathlib.Path('/Users/lijianqiang/Downloads/CMR_A4_Template.xlsx')
out['cmr_template']={'exists':p.exists(),'path':str(p),'sha256':hashlib.sha256(p.read_bytes()).hexdigest() if p.exists() else None}
json.dump(out,open('office_engine/docs/verification/evidence/PVT_20261203/preflight_target.json','w'),ensure_ascii=False,indent=2,default=str)
print(json.dumps(out,ensure_ascii=False,indent=2,default=str))
