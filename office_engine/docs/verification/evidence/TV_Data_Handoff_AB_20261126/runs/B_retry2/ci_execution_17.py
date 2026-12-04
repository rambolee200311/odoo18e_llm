wb2=openpyxl.load_workbook(out_path)
wb2.sheetnames, wb2['入库明细位置'].max_row, [wb2['入库明细位置'].cell(1,c).value for c in range(1,6)], wb2['入库明细位置'].column_dimensions['D'].hidden
