# root map
detail_to_order={}
order_meta={}
for r in rootrecs:
    oid, onum=r['inbound_order_id']
    order_meta[oid]=(onum,r['id'],r.get('move_line_ids',[]))
    for did in r.get('move_line_ids',[]):
        if did in detail_to_order and detail_to_order[did]!=oid:
            print("dup", did)
        detail_to_order[did]=oid
len(detail_to_order), len(rel['records']), set(x['id'] for x in rel['records'])-set(detail_to_order)
