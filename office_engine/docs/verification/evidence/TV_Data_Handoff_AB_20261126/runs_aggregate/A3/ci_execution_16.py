all_locs=sorted(set(v for vals in loc_by_order.values() for v in vals))
len(all_locs), all_locs[:30], [(oid, vals) for oid,vals in loc_distinct.items() if len(vals)>1][:10]
