wb_ids={ws.cell(row=i,column=5).value for i in range(2,ws.max_row+1)}
json_ids={r.get('record_id') for r in records}
len(wb_ids), len(json_ids), len(wb_ids-json_ids), len(json_ids-wb_ids), list(json_ids-wb_ids)[:10]
