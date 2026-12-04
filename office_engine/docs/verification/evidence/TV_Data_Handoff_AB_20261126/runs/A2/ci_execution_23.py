sheet_ids=set(order_by_id)
root_ids=set(i[0] for i in pmap.values())
len(sheet_ids), len(root_ids), sheet_ids-root_ids, root_ids-sheet_ids
