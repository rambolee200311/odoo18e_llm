pickings=data['dataset']['root']['records']
pmap={p['id']:p['inbound_order_id'] for p in pickings}
# order sheet map
with zipfile.ZipFile(xlsx) as z:
    root_xml=ET.fromstring(z.read('xl/worksheets/sheet1.xml'))
    rows=[]
    for row in root_xml.find('m:sheetData',NS).findall('m:row',NS):
        vals={}
        for c in row.findall('m:c',NS):
            ref=c.attrib['r']; col=re.match(r'([A-Z]+)',ref).group(1)
            vals[col]=cell_value(c)
        rows.append(vals)
headers=rows[0]
headers
