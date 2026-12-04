wbi=openpyxl.load_workbook(input_xlsx, data_only=False)
wbo=openpyxl.load_workbook(output_xlsx, data_only=False)
wsi=wbi['入库订单']; wso=wbo['入库订单']
same = (wsi.max_row,wsi.max_column)==(wso.max_row,wso.max_column) and all(wsi.cell(r,c).value==wso.cell(r,c).value for r in range(1,wsi.max_row+1) for c in range(1,wsi.max_column+1))
dws=wbo['入库明细位置']
headers_out=[dws.cell(1,c).value for c in range(1,6)]
hidden=[dws.column_dimensions[c].hidden for c in 'ABCDE']
same, headers_out, hidden, dws.max_row-1, len(ml)
