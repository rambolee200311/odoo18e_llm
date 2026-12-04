order_map={}
for row in ws.iter_rows(min_row=2, values_only=False):
    rid=row[4].value
    order_map[rid]=(row[0].value,row[1].value)
missing=[r['record_id'] for r in records if r['record_id'] not in order_map]
len(missing), missing[:10]
