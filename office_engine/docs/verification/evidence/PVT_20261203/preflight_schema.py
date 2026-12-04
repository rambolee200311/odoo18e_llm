import json
from datetime import date
out={'database':env.cr.dbname,'uid':2,'used_sudo':False,'models':{},'samples':{}}
user_env=env(user=2)
need=['world.depot.inbound.order','world.depot.inbound.order.product','world.depot.inbound.order.products.pallet','world.depot.inbound.order.actual.pallet','world.depot.outbound.order','world.depot.outbound.order.product','world.depot.outbound.order.pack.info','world.depot.outbound.order.pack.product','stock.quant','stock.move.line','stock.lot','stock.quant.package','product.template','product.product','res.partner','project.project']
for mn in need:
 if mn not in user_env.registry.models: continue
 m=user_env[mn]
 try: access=user_env['ir.model.access'].check(mn,'read',raise_exception=False)
 except Exception as e: access=f'{type(e).__name__}: {e}'
 fields={n:{'type':f.type,'relation':f.comodel_name,'label':f.string,'store':f.store,'compute':bool(f.compute),'related':f.related,'selection_definition':repr(f.selection) if f.type=='selection' and not f.compute else None} for n,f in m._fields.items()}
 out['models'][mn]={'description':m._description,'read_access':access,'fields':fields}
 try:
  rs=m.search([],order='id desc',limit=4)
  out['samples'][mn]=[{k:(v.display_name if getattr(v,'_name',None) else v) for k,v in r.read(list(fields)) [0].items() if k in ['id','name','display_name','billno','owner','project','partner_id','customer_id','date','i_date','o_date','state','status','type','picking_id','product_id','product_ids','pallet_id','pack_id','package_id','inbound_order_id','outbound_order_id','quantity','qty','ref','reference','location_id','lot_id','owner_id','default_code','product_tmpl_id','inbound_order_product_ids','outbound_order_product_ids','outbound_order_pack_ids']} for r in rs]
 except Exception as e: out['samples'][mn]=f'{type(e).__name__}: {e}'
json.dump(out,open('office_engine/docs/verification/evidence/PVT_20261203/preflight_schema.json','w'),ensure_ascii=False,indent=2,default=str)
print(json.dumps({'database':out['database'],'uid':2,'models':{k:{'description':v['description'],'read_access':v['read_access'],'fields':list(v['fields'])} for k,v in out['models'].items()},'samples':out['samples']},ensure_ascii=False,indent=2,default=str))
