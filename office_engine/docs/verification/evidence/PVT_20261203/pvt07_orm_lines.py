u=env(user=2); order=u['world.depot.outbound.order'].browse(3298).exists(); rows=[]
for l in order.outbound_order_product_ids:
    p=l.product_id
    rows.append({'line_id':l.id,'product_id':p.id if p else None,'product_code':p.default_code if p else None,'product_name':p.name if p else None,'quantity':l.quantity,'line_adr':getattr(l,'adr',None),'line_un_number':getattr(l,'un_number',None),'product_is_dg':getattr(p,'is_dg',None) if p else None,'product_un_code':getattr(p,'un_code',None) if p else None,'adr_class_name':getattr(p,'adr_class_name',None) if p else None,'adr_class':getattr(p,'adr_class',None) if p else None,'adr_packing_group':getattr(p,'adr_packing_group',None) if p else None})
print({'uid':2,'used_sudo':False,'rows':rows})
