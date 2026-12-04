from copy import copy
input_xlsx='/mnt/data/d021a8ba5ac3f2ee229951c96fe6d3dd-input.xlsx'
output_xlsx='/mnt/data/completed_inbound_detail_locations.xlsx'

# Capture existing workbook cell values and worksheet metadata for validation.
original_values = {
    ws.title: [[cell.value for cell in row] for row in ws.iter_rows()]
}

# Remove target sheet if somehow present, then create it.
if '入库明细位置' in wb.sheetnames:
    del wb['入库明细位置']
detail_ws = wb.create_sheet('入库明细位置')

headers = ['订单编号', 'Ref', '目标位置', '__office_order_id', '__office_detail_id']
for col_idx, header in enumerate(headers, start=1):
    cell = detail_ws.cell(row=1, column=col_idx, value=header)
    # Match the existing workbook's header style when available.
    cell._style = copy(ws['A1']._style)
    cell.number_format = ws['A1'].number_format
    cell.alignment = copy(ws['A1'].alignment)
    cell.font = copy(ws['A1'].font)
    cell.fill = copy(ws['A1'].fill)
    cell.border = copy(ws['A1'].border)
    cell.protection = copy(ws['A1'].protection)

detail_rows = []
for order in records:
    order_id = order['record_id']
    order_no, ref = order_map[order_id]  # resolved by explicit workbook identity
    picking = (order.get('relations') or {}).get('stock_picking_id') or {}
    move_lines = (picking.get('relations') or {}).get('move_line_ids') or []
    for detail in move_lines:
        fields = detail.get('fields') or {}
        location_obj = fields.get('location_dest_id') or {}
        target_location = location_obj.get('complete_name', '')
        detail_rows.append([order_no, ref, target_location, order_id, detail.get('record_id')])

for row_idx, values in enumerate(detail_rows, start=2):
    for col_idx, value in enumerate(values, start=1):
        detail_ws.cell(row=row_idx, column=col_idx, value=value)

# Hide identity columns while retaining them in the sheet.
detail_ws.column_dimensions['D'].hidden = True
detail_ws.column_dimensions['E'].hidden = True

# Practical formatting; does not alter the original worksheet.
detail_ws.freeze_panes = 'A2'
detail_ws.auto_filter.ref = f'A1:E{len(detail_rows)+1}'
detail_ws.column_dimensions['A'].width = 20
detail_ws.column_dimensions['B'].width = 26
detail_ws.column_dimensions['C'].width = 30
detail_ws.column_dimensions['D'].width = 20
detail_ws.column_dimensions['E'].width = 20

# Save and validate.
wb.save(output_xlsx)

# Reload and validate preservation and output structure.
check_wb = openpyxl.load_workbook(output_xlsx)
check_ws = check_wb['入库订单']
check_detail = check_wb['入库明细位置']
preserved = [[cell.value for cell in row] for row in check_ws.iter_rows()] == original_values['入库订单']
check_detail.max_row, check_detail.max_column, preserved, check_detail.sheet_state, check_detail.column_dimensions['D'].hidden, check_detail.column_dimensions['E'].hidden
