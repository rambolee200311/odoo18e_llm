import openpyxl, copy, json, os, zipfile, xml.etree.ElementTree as ET
input_xlsx='/mnt/data/d021a8ba5ac3f2ee229951c96fe6d3dd-input.xlsx'
output_xlsx='/mnt/data/completed_inbound_orders.xlsx'
# by_orderid already computed in analysis; rebuild robustly
payload=json.load(open('/mnt/data/file-4D9S8PokUfJmwq5ZkVC1mU-dataset.json',encoding='utf-8'))
ds=payload['dataset']
move_by_id={r['id']:r for r in ds['relations']['move_lines']['records']}
locations_by_order_id={}
for rr in ds['root']['records']:
    oid=rr['inbound_order_id'][0]
    seen=set(); locs=[]
    for mid in rr.get('move_line_ids',[]):
        mr=move_by_id.get(mid)
        if not mr: continue
        lv=mr.get('location_dest_id')
        name=lv[1] if isinstance(lv,list) and len(lv)>1 else (lv if isinstance(lv,str) else None)
        if name and name not in seen:
            seen.add(name); locs.append(name)
    locations_by_order_id[oid]='、'.join(locs)

wb2=openpyxl.load_workbook(input_xlsx)
ws=wb2['入库订单']
# verify shape
ws.max_row, ws.max_column, [ws.cell(1,c).value for c in range(1,ws.max_column+1)]
