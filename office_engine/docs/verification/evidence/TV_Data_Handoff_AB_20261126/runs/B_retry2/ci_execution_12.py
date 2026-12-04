def get_moves(r):
    rel=r.get('relations') or {}
    pick=rel.get('stock_picking_id') or {}
    prel=pick.get('relations') or {}
    return prel.get('move_line_ids') or []
counts=[len(get_moves(r)) for r in records]
sum(counts), min(counts), max(counts), sum(c==0 for c in counts)
