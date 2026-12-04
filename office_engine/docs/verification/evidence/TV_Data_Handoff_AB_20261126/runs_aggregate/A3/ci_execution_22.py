def cell_text(c):
    if c.get('t')=='inlineStr':
        t=c.find('a:is/a:t',ns)
        return t.text if t is not None else ''
    v=c.find('a:v',ns)
    return v.text if v is not None else ''
sheet_order_ids=[]
for row in list(rows)[1:]:
    cells={c.get('r'):cell_text(c) for c in row}
    sheet_order_ids.append(int(cells.get(f'E{row.get("r")}') or 0))
len(sheet_order_ids), sheet_order_ids[:5], sheet_order_ids[-5:], set(sheet_order_ids)-set(loc_distinct), len(set(sheet_order_ids)&set(loc_distinct))
