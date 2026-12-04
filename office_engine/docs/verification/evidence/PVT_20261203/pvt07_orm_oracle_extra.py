import json
u=env(user=2)
o=u['world.depot.outbound.order'].browse(3298).exists()
partner_fields=['id','name','street','street2','zip','city','country_id','phone','email']
def partner(p):
    return {f:(p[f].display_name if p._fields[f].type=='many2one' and p[f] else p[f]) for f in partner_fields if f in p._fields}
owner=o.owner
unload=o.unload_company
product=o.outbound_order_product_ids.filtered(lambda x:x.product_id.default_code=='CV030174').product_id
candidate_fields=[n for n,f in product._fields.items() if any(q in (n+' '+str(f.string)).lower() for q in ['adr','danger','un number','hazard','transport','packing group'])]
result={'uid':2,'used_sudo':False,'order':{'id':o.id,'billno':o.billno,'date':str(o.date),'reference':o.reference,'load_ref':o.load_ref,'load_date':str(o.load_date or ''),'actual_outbound_datetime':str(o.actual_outbound_datetime or ''),'delivery_company':o.delivery_company.display_name if o.delivery_company else None,'delivery_street':o.delivery_street,'delivery_city':o.delivery_city,'delivery_zip':o.delivery_zip,'delivery_country':o.delivery_country_id.name if o.delivery_country_id else None,'owner':partner(owner),'unload_company':partner(unload),'warehouse':o.warehouse.display_name if o.warehouse else None,'warehouse_partner':partner(o.warehouse.partner_id) if o.warehouse and o.warehouse.partner_id else None,'pack_type':o.pack_type,'pallets':o.pallets},'dangerous_product_id':product.id,'dangerous_product_code':product.default_code,'dangerous_product_metadata_fields':{n:product._fields[n].string for n in candidate_fields},'dangerous_product_metadata_values':{n:product[n].display_name if product._fields[n].type=='many2one' and product[n] else product[n] for n in candidate_fields}}
print(json.dumps(result,ensure_ascii=False,indent=2,default=str))
