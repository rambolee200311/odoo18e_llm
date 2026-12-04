import openpyxl, os
book=openpyxl.load_workbook(out,data_only=False)
book.sheetnames, book['月度汇总']['F3'].value, book['月度汇总']['H3'].value, book['入库订单明细'].max_row, book['出库订单明细'].max_row
