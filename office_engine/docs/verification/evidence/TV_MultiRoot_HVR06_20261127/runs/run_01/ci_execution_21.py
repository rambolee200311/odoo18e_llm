import xlsxwriter, os, math
out='/mnt/data/hvr06_multiroot.xlsx'
wb=xlsxwriter.Workbook(out)
# formats
title_fmt=wb.add_format({'bold':True,'font_color':'#FFFFFF','bg_color':'#1F4E78','align':'center','valign':'vcenter','border':1})
header_fmt=wb.add_format({'bold':True,'font_color':'#FFFFFF','bg_color':'#5B9BD5','align':'center','valign':'vcenter','border':1,'text_wrap':True})
subheader_fmt=wb.add_format({'bold':True,'font_color':'#FFFFFF','bg_color':'#70AD47','align':'center','valign':'vcenter','border':1})
date_fmt=wb.add_format({'num_format':'yyyy-mm-dd','border':1})
text_fmt=wb.add_format({'border':1})
num_fmt=wb.add_format({'num_format':'0.00','border':1})
int_fmt=wb.add_format({'num_format':'0','border':1})
month_fmt=wb.add_format({'num_format':'yyyy-mm','border':1})
# Summary
ws=wb.add_worksheet('月度汇总')
ws.freeze_panes(1,0)
headers=['月份','产品编码','产品名称','入库数量','出库数量','结余数量']
ws.write_row(0,0,headers,header_fmt)
for r,row in enumerate(summary,1):
    ws.write(r,0,row[0],text_fmt)
    ws.write(r,1,row[1],text_fmt)
    ws.write(r,2,row[2],text_fmt)
    ws.write_number(r,3,row[3],num_fmt)
    ws.write_number(r,4,row[4],num_fmt)
    ws.write_number(r,5,row[5],num_fmt)
# counts block
ws.write(0,7,'月份',subheader_fmt); ws.write(0,8,'入库订单数',subheader_fmt); ws.write(0,9,'出库订单数',subheader_fmt)
months=['2026-06','2026-07','2026-08','2026-09']
for i,m in enumerate(months,1):
    ws.write(i,7,m,text_fmt); ws.write_number(i,8,len(in_order_month.get(m,set())),int_fmt); ws.write_number(i,9,len(out_order_month.get(m,set())),int_fmt)
# tables
ws.add_table(0,0,len(summary),5,{'name':'MonthlySummary','style':'Table Style Medium 2','columns':[{'header':h} for h in headers]})
ws.add_table(0,7,4,9,{'name':'MonthlyOrderCounts','style':'Table Style Medium 4','columns':[{'header':'月份'},{'header':'入库订单数'},{'header':'出库订单数'}]})
ws.set_column('A:A',12); ws.set_column('B:B',15); ws.set_column('C:C',42); ws.set_column('D:F',12); ws.set_column('H:H',12); ws.set_column('I:J',12)
# Details helper
def write_detail(name, rows, table_name):
    sh=wb.add_worksheet(name)
    sh.freeze_panes(1,0)
    hs=['订单编号','Ref','订单日期','产品编码','产品名称','数量']
    sh.write_row(0,0,hs,header_fmt)
    for r,row in enumerate(rows,1):
        sh.write(r,0,row[0],text_fmt); sh.write(r,1,row[1],text_fmt); sh.write_datetime(r,2,datetime.combine(row[2], datetime.min.time()),date_fmt)
        sh.write(r,3,row[3],text_fmt); sh.write(r,4,row[4],text_fmt); sh.write_number(r,5,row[5],num_fmt)
    sh.add_table(0,0,len(rows),5,{'name':table_name,'style':'Table Style Medium 2','columns':[{'header':h} for h in hs]})
    sh.set_column('A:A',18); sh.set_column('B:B',24); sh.set_column('C:C',12); sh.set_column('D:D',15); sh.set_column('E:E',42); sh.set_column('F:F',12)
    return sh
write_detail('入库订单明细',in_rows,'InboundDetails')
write_detail('出库订单明细',out_rows,'OutboundDetails')
wb.close()
os.path.getsize(out)
