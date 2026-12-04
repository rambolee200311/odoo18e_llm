import xlsxwriter, os, math, json
out='/mnt/data/hvr06_multiroot.xlsx'
wb=xlsxwriter.Workbook(out)
# formats
title_fmt=wb.add_format({'bold':True,'font_size':14,'font_color':'#1F2937','bg_color':'#DCE6F1','align':'left','valign':'vcenter'})
header_fmt=wb.add_format({'bold':True,'font_color':'#FFFFFF','bg_color':'#1F4E78','border':1,'align':'center','valign':'vcenter','text_wrap':True})
text_fmt=wb.add_format({'border':1,'valign':'vcenter'})
date_fmt=wb.add_format({'border':1,'num_format':'yyyy-mm-dd','valign':'vcenter'})
num_fmt=wb.add_format({'border':1,'num_format':'#,##0.00','valign':'vcenter'})
int_fmt=wb.add_format({'border':1,'num_format':'#,##0','valign':'vcenter'})
month_fmt=wb.add_format({'border':1,'num_format':'@','valign':'vcenter'})
balance_fmt=wb.add_format({'border':1,'num_format':'#,##0.00','valign':'vcenter'})
section_fmt=wb.add_format({'bold':True,'font_color':'#FFFFFF','bg_color':'#5B9BD5','border':1,'align':'center'})
# summary
ws=wb.add_worksheet('月度汇总')
ws.freeze_panes(2,0)
ws.merge_range('A1:F1','HOYMILES 主项目仓储月度汇总（2026年6月—9月）',title_fmt)
headers=['月份','产品编码','产品名称','入库数量','出库数量','结余数量']
ws.write_row('A2',headers,header_fmt)
for r,row in enumerate(summary, start=2):
    ws.write(r,0,row[0],month_fmt)
    ws.write(r,1,row[1],text_fmt)
    ws.write(r,2,row[2],text_fmt)
    ws.write_number(r,3,row[3],num_fmt)
    ws.write_number(r,4,row[4],num_fmt)
    ws.write_formula(r,5,f'=D{r+1}-E{r+1}',balance_fmt,row[3]-row[4])
# counts section
ws.merge_range('H1:J1','月度订单数',title_fmt)
ws.write_row('H2',['月份','入库订单数','出库订单数'],header_fmt)
months=['2026-06','2026-07','2026-08','2026-09']
for i,m in enumerate(months,start=2):
    ws.write(i,7,m,month_fmt)
    ws.write_number(i,8,in_orders[m],int_fmt)
    ws.write_number(i,9,out_orders[m],int_fmt)
ws.set_column('A:A',11); ws.set_column('B:B',16); ws.set_column('C:C',42)
ws.set_column('D:F',14); ws.set_column('H:H',11); ws.set_column('I:J',14)
ws.autofilter(1,0,1+len(summary),5)
# tables
ws.add_table(1,0,1+len(summary),5,{'name':'MonthlySummary','style':'Table Style Medium 2','columns':[{'header':h} for h in headers]})
ws.add_table(1,7,1+len(months),9,{'name':'MonthlyOrderCounts','style':'Table Style Medium 4','columns':[{'header':h} for h in ['月份','入库订单数','出库订单数']]})
# inbound details
wi=wb.add_worksheet('入库订单明细')
wi.freeze_panes(1,0)
ih=['订单编号','Ref','订单日期','产品编码','产品名称','数量']
wi.write_row(0,0,ih,header_fmt)
for r,row in enumerate(in_rows,start=1):
    wi.write(r,0,row[0],text_fmt); wi.write(r,1,row[1],text_fmt); wi.write_datetime(r,2,row[2],date_fmt)
    wi.write(r,3,row[3],text_fmt); wi.write(r,4,row[4],text_fmt); wi.write_number(r,5,row[5],num_fmt)
wi.set_column('A:A',18); wi.set_column('B:B',22); wi.set_column('C:C',12); wi.set_column('D:D',16); wi.set_column('E:E',42); wi.set_column('F:F',12)
wi.add_table(0,0,len(in_rows),5,{'name':'InboundDetails','style':'Table Style Medium 2','columns':[{'header':h} for h in ih]})
# outbound
wo=wb.add_worksheet('出库订单明细')
wo.freeze_panes(1,0)
oh=ih.copy()
wo.write_row(0,0,oh,header_fmt)
for r,row in enumerate(out_rows,start=1):
    wo.write(r,0,row[0],text_fmt); wo.write(r,1,row[1],text_fmt); wo.write_datetime(r,2,row[2],date_fmt)
    wo.write(r,3,row[3],text_fmt); wo.write(r,4,row[4],text_fmt); wo.write_number(r,5,row[5],num_fmt)
wo.set_column('A:A',18); wo.set_column('B:B',22); wo.set_column('C:C',12); wo.set_column('D:D',16); wo.set_column('E:E',42); wo.set_column('F:F',12)
wo.add_table(0,0,len(out_rows),5,{'name':'OutboundDetails','style':'Table Style Medium 2','columns':[{'header':h} for h in oh]})
wb.close()
os.path.getsize(out)
