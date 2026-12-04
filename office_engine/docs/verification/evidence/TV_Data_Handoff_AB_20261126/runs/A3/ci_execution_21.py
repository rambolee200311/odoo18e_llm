# verification counts, preserve source sheet formatting not necessary
dws2=wb2[newname]
detail_ids=[dws2.cell(r,5).value for r in range(2,dws2.max_row+1)]
len(detail_ids), len(set(detail_ids)), len(rel['records']), sum(1 for d in rel['records'] if not d.get('location_dest_id'))
