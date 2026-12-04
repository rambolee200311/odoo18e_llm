import json
u=env(user=2); out={'db':env.cr.dbname,'uid':2,'models':{},'runs':{}}
for mn in ['product.template','product.product','world.depot.inbound.order','world.depot.outbound.order','world.depot.inbound.order.product','world.depot.inbound.order.products.pallet','world.depot.outbound.order.product','world.depot.outbound.order.pack.info','world.depot.outbound.order.pack.product']:
 if mn not in u.registry.models: continue
 m=u[mn]
 out['models'][mn]={'description':m._description,'fields':{n:{'type':f.type,'relation':f.comodel_name,'label':f.string} for n,f in m._fields.items() if any(s in n.lower() for s in ['owner','customer','partner','project','order','product','date','state','status','type','pack','pallet','quantity','ref','category','unit','barcode','hs','weight','volume','lot','location','expiration','address','city','zip','street'])}}
for mn,dtfield in [('world.depot.inbound.order','date'),('world.depot.outbound.order','date')]:
 m=u[mn]
 for start,end,key in [('2026-06-01','2026-10-01','jun_sep'),('2026-11-01','2026-12-01','nov')]:
  dom=[(dtfield,'>=',start),(dtfield,'<',end)]
  recs=m.search(dom)
  group={}
  for r in recs:
   owner=r.owner.display_name or '(none)'; state=r.state or '(none)'; typ=r.type or '(none)'
   group.setdefault((owner,state,typ),0); group[(owner,state,typ)]+=1
  out['runs'].setdefault(mn,{})[key]={'total':len(recs),'groups':[{'owner':k[0],'state':k[1],'type':k[2],'count':v} for k,v in sorted(group.items(), key=lambda x:-x[1])[:100]]}
# products template see customer/project relations
p=u['product.template']; out['product_customer_rel_fields']={n:{'type':f.type,'relation':f.comodel_name,'label':f.string} for n,f in p._fields.items() if any(s in n.lower() for s in ['owner','customer','partner','project','client'])}
# provider and model availability, no credentials
out['llm_models']=[{'id':r.id,'name':r.name,'provider':r.provider_id.name,'service':r.provider_id.service} for r in u['llm.model'].search([('name','in',['gpt-6-luna','gpt-6-sol'])])]
json.dump(out,open('office_engine/docs/verification/evidence/PVT_20261203/preflight_counts.json','w'),ensure_ascii=False,indent=2,default=str)
print(json.dumps(out,ensure_ascii=False,indent=2,default=str))
