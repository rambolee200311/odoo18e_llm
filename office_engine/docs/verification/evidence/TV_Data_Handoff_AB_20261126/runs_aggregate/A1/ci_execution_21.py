ids=[int(r[4]) for r in rows[1:]]
missing=[i for i in ids if i not in by_orderid]
len(ids), missing, [r for r in rows[1:] if int(r[4]) in missing]
