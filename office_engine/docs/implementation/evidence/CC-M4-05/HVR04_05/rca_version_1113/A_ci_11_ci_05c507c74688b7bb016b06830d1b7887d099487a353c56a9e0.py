wbv=load_workbook(out, data_only=False)
wsv=wbv['入库订单']
print(wbv.sheetnames,wsv.max_row,wsv.max_column,wsv.column_dimensions['E'].hidden)
print([wsv.cell(1,c).value for c in range(1,6)])
print([wsv.cell(2,c).value for c in range(1,6)])
print([wsv.cell(wsv.max_row,c).value for c in range(1,6)])
