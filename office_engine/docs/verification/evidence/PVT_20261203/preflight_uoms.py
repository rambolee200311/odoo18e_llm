import json
u=env(user=2); out=[]
for pid in [40,44,289,1097,1331,1487,224,441,118,36]:
 p=u['res.partner'].browse(pid)
 qs=u['stock.quant'].search([('owner_id','=',pid),('quantity','>',0),('location_id.usage','=','internal')])
 rows={}
 for q in qs:
  if not q.product_id: continue
  key=(q.product_id.uom_id.id,q.product_id.uom_id.display_name)
  rows.setdefault(key,{'rows':0,'products':set(),'lots':set()})
  rows[key]['rows']+=1;rows[key]['products'].add(q.product_id.id)
  if q.lot_id:rows[key]['lots'].add(q.lot_id.id)
 out.append({'customer_id':pid,'customer':p.display_name,'quant_rows':len(qs),'units':[{'uom':k[1],'rows':v['rows'],'products':len(v['products']),'lots':len(v['lots'])} for k,v in rows.items()]})
print(json.dumps({'database':env.cr.dbname,'uid':2,'used_sudo':False,'results':out},ensure_ascii=False,indent=2))
json.dump(out,open('office_engine/docs/verification/evidence/PVT_20261203/preflight_uoms.json','w'),ensure_ascii=False,indent=2)
