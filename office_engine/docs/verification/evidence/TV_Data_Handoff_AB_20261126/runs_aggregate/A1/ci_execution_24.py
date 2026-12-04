# Write new column H only, leaving A:G unchanged.
ws['H1']='目标位置'
for r in range(1, ws.max_row+1):
    src=ws.cell(r,7)
    dst=ws.cell(r,8)
    if r>1:
        order_id=ws.cell(r,5).value
        try: order_id=int(order_id)
        except: order_id=None
        dst.value=locations_by_order_id.get(order_id, '')
    # copy adjacent column formatting / protection / alignment
    if src.has_style:
        dst._style=copy.copy(src._style)
    if src.number_format:
        dst.number_format=src.number_format
    if src.font:
        dst.font=copy.copy(src.font)
    if src.fill:
        dst.fill=copy.copy(src.fill)
    if src.border:
        dst.border=copy.copy(src.border)
    if src.alignment:
        dst.alignment=copy.copy(src.alignment)
    if src.protection:
        dst.protection=copy.copy(src.protection)
# restore header text after style copy
ws['H1']='目标位置'
ws.column_dimensions['H'].width=28

# Extend the existing table, if present, to include the appended column.
for table in ws.tables.values():
    if table.ref == f"A1:G{ws.max_row}":
        table.ref = f"A1:H{ws.max_row}"

wb2.save(output_xlsx)
os.path.getsize(output_xlsx)
