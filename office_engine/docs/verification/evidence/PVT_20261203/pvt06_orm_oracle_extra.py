import json
from odoo.tools import html2plaintext
uid=2
order=env(user=uid)['world.depot.outbound.order'].browse(3308).exists()
pack_fields=['id','pack_number','count','pack_owner','length','width','height','volume','gross_weight','net_weight','tare_weight','product_description','pack_product_ids']
rows=[]
for pack in order.outbound_order_pack_ids:
    children=[]
    for child in pack.pack_product_ids:
        children.append({'id':child.id,'product_id':child.product_id.id if child.product_id else None,'product_code':child.product_id.default_code if child.product_id else '', 'product_name':child.product_id.name if child.product_id else '', 'quantity':child.quantity,'weight':child.weight,'total_weight':child.total_weight})
    rows.append({name: (pack[name].ids if pack._fields[name].type=='one2many' else pack[name].id if pack._fields[name].type=='many2one' else pack[name]) for name in pack_fields if name!='pack_product_ids'} | {'children':children})
result={'uid':uid,'used_sudo':False,'order_id':order.id,'order_number':order.billno,'order_pack_type':order.pack_type,'order_pallets':order.pallets,'packages':rows}
print(json.dumps(result,ensure_ascii=False,indent=2,default=str))
