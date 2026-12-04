# Compare pair order and records order per picking
pairs_by_picking=defaultdict(list)
for pid,mlid in ds['relations']['move_lines']['pairs']:
    pairs_by_picking[pid].append(mlid)
records_by_picking=defaultdict(list)
for r in ml_records:
    pid=r['picking_id'][0]
    records_by_picking[pid].append(r['id'])
sum(pairs_by_picking[k]==records_by_picking[k] for k in pairs_by_picking), len(pairs_by_picking), [(k, pairs_by_picking[k][:3], records_by_picking[k][:3]) for k in pairs_by_picking if pairs_by_picking[k]!=records_by_picking[k]][:2]
