# Validation
orig_wb=openpyxl.load_workbook(xlsx_path, data_only=False)
new_wb=openpyxl.load_workbook(out, data_only=False)
orig_ws=orig_wb['入库订单']
new_orig_ws=new_wb['入库订单']
same_values = (
    orig_ws.max_row == new_orig_ws.max_row and
    orig_ws.max_column == new_orig_ws.max_column and
    all(orig_ws.cell(r,c).value == new_orig_ws.cell(r,c).value
        for r in range(1, orig_ws.max_row+1)
        for c in range(1, orig_ws.max_column+1))
)
dws=new_wb['入库明细位置']
checks={
    'existing_sheet_unchanged': same_values,
    'detail_data_rows': dws.max_row-1,
    'expected_detail_rows': len(details),
    'identity_columns_hidden': (dws.column_dimensions['D'].hidden, dws.column_dimensions['E'].hidden),
    'headers': [dws.cell(1,c).value for c in range(1,6)],
}
checks
