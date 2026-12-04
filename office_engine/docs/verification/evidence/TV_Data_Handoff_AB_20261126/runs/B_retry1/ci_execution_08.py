ws=wb['入库订单']
print(ws.max_row, ws.max_column)
print([ws.cell(1,c).value for c in range(1,ws.max_column+1)])
print([ws.cell(2,c).value for c in range(1,ws.max_column+1)])
print(ws.freeze_panes, ws.auto_filter.ref)
