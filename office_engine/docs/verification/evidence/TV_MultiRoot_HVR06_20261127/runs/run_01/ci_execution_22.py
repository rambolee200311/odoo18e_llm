import openpyxl, os
wbf=openpyxl.load_workbook(out, data_only=False)
wbf.sheetnames, wbf['月度汇总'].max_row, wbf['入库订单明细'].max_row, wbf['出库订单明细'].max_row
