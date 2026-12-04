ws=wb['入库订单']
ids=[ws.cell(r,5).value for r in range(2,ws.max_row+1)]
missing=[x for x in ids if x not in orderid_to_root]
missing[:20], len(missing), [x for x in ids if x in locs][:5], len(set(ids))
