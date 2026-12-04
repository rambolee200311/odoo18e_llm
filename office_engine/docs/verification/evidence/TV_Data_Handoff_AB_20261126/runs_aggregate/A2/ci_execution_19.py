out='/mnt/data/入库订单_已补充目标位置.xlsx'
wb2=openpyxl.load_workbook(out, data_only=False)
ws2=wb2['入库订单']
ws2.max_row, ws2.max_column, [ws2.cell(1,c).value for c in range(1,9)], ws2['H2'].value, ws2['H226'].value
