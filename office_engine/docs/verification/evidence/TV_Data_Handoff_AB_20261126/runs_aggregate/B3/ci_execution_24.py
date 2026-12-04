out='/mnt/data/completed_inbound_orders.xlsx'
sheet_mod=sheet_text
sheet_mod=sheet_mod.replace('ref="A1:G226"', 'ref="A1:H226"', 1)
sheet_mod=sheet_mod.replace('</cols>', '<col width="40" customWidth="1" min="8" max="8"/></cols>', 1)

# Insert H1
h1='<c r="H1" s="1" t="inlineStr"><is><t>目标位置</t></is></c>'
sheet_mod=sheet_mod.replace('</row>', h1+'</row>', 1)

# For each data row, replace closing row one by one using row number positions
for rnum in range(2,227):
    loc=locmap.get(row_map.get(rnum,''),'')
    if loc:
        cell=f'<c r="H{rnum}" s="2" t="inlineStr"><is><t>{escape(loc)}</t></is></c>'
        # target exact row substring
        pat=f'<row r="{rnum}"'
        start=sheet_mod.find(pat)
        if start<0: raise ValueError(rnum)
        end=sheet_mod.find('</row>', start)
        if end<0: raise ValueError(rnum)
        sheet_mod=sheet_mod[:end]+cell+sheet_mod[end:]
# Verify H cell count
print(sheet_mod.count('r="H'), sheet_mod[:300], sheet_mod[-300:])
