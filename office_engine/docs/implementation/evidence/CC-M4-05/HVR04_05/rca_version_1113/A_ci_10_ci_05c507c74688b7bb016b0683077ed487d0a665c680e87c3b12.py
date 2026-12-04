from copy import copy
out='/mnt/data/HOYMILES_inbound_orders_candidate.xlsx'
wb=load_workbook(carrier)
ws=wb['Sheet1']
ws.title='入库订单'
# Header
headers=['订单编号','Ref','订单日期','托盘数量','__office_record_id']
for c,h in enumerate(headers,1):
    cell=ws.cell(1,c,h)
    cell.font=Font(bold=True,color='FFFFFF')
    cell.fill=PatternFill('solid', fgColor='1F4E78')
    cell.alignment=Alignment(horizontal='center', vertical='center')
    cell.border=Border(bottom=Side(style='thin', color='D9EAF7'))
# rows
rows=data['provider_projection']['root_rows']
for r_idx, rec in enumerate(rows, start=2):
    f=rec['fields']
    vals=[f['billno'], f['reference'], f['date'], f['pallets'], rec['record_id']]
    for c,val in enumerate(vals,1):
        cell=ws.cell(r_idx,c,val)
        cell.alignment=Alignment(vertical='center')
        if c==3:
            cell.number_format='yyyy-mm-dd'
# hide identity
ws.column_dimensions['E'].hidden=True
# widths
for col,width in {'A':20,'B':26,'C':14,'D':12,'E':18}.items():
    ws.column_dimensions[col].width=width
ws.freeze_panes='A2'
ws.auto_filter.ref=f"A1:D{len(rows)+1}"
ws.sheet_view.showGridLines=False
ws.row_dimensions[1].height=22
# add Excel table only visible columns? Table can cover A:E but hidden identity is okay
tab=Table(displayName='InboundOrdersCandidate', ref=f'A1:E{len(rows)+1}')
style=TableStyleInfo(name='TableStyleMedium2', showFirstColumn=False, showLastColumn=False, showRowStripes=True, showColumnStripes=False)
tab.tableStyleInfo=style
ws.add_table(tab)
# workbook properties
wb.properties.title='HOYMILES 入库订单候选'
wb.properties.subject='2026年6月至9月入库订单候选'
wb.properties.creator='Hosted Code Interpreter'
wb.save(out)
print(out, os.path.getsize(out), len(rows))
