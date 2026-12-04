details=[]
missing=[]
for rec in ml['records']:
    picking_id=rec['picking_id'][0]
    if picking_id not in pmap:
        missing.append(rec)
    else:
        oid, oname=pmap[picking_id]
        d=order_by_id.get(oid)
        details.append((rec['id'],oid,oname,rec.get('location_dest_id',[None,''])[1] if rec.get('location_dest_id') else ''))
len(details), len(missing), missing[:2], details[:3]
