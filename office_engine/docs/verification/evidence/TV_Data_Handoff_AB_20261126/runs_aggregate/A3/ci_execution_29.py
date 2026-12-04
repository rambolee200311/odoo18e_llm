zfi=zipfile.ZipFile(xlsx)
orig=ET.fromstring(zfi.read('xl/worksheets/sheet1.xml'))
def map_cells(root, upto='G'):
    out={}
    for row in root.find(f'{{{MAIN}}}sheetData'):
        for c in row:
            ref=c.get('r')
            if ref[0] <= upto:
                out[ref]=(c.get('t'), c.get('s'), cell_text(c))
    return out
m1=map_cells(orig); m2=map_cells(s2)
len(m1), len(m2), m1==m2
