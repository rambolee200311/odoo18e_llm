sum(1 for r in ml['records'] if not r.get('location_dest_id') or len(r['location_dest_id'])<2 or not r['location_dest_id'][1]), sum(1 for _,_,_,loc in details if loc=='')
