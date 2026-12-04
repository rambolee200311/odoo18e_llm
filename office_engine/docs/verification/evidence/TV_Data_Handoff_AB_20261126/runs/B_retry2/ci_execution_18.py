detail_ids=[m.get('record_id') for r in records for m in get_moves(r)]
len(detail_ids), len(set(detail_ids)), len([None for x in detail_ids if x is None])
