ws=wb['入库订单']
ws.max_row, ws.max_column, [ws.cell(1,c).value for c in range(1, ws.max_column+1)]
