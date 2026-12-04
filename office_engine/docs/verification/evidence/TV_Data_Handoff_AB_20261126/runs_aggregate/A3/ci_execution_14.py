root_records=ds['root']['records']
ml_records=ds['relations']['move_lines']['records']
root_by_picking={r['id']: r.get('inbound_order_id') for r in root_records}
ml_by_id={r['id']:r for r in ml_records}
# validate relation pairs
bad=[]
for pid, mlid in ds['relations']['move_lines']['pairs']:
    if pid not in root_by_picking or mlid not in ml_by_id:
        bad.append((pid,mlid))
len(root_records), len(ml_records), len(bad), list(root_by_picking.items())[:3]
