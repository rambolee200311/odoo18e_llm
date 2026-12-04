orig=openpyxl.load_workbook(input_xlsx, data_only=False)
new=openpyxl.load_workbook(output_xlsx, data_only=False)
wo=orig['入库订单']; wn=new['入库订单']
assert wn.max_row==226 and wn.max_column==8
assert [wn.cell(1,c).value for c in range(1,9)]==['订单编号','Ref','订单日期','托盘数量','__office_record_id','是否完成入库','入库单完成日期','目标位置']
for r in range(1,227):
    for c in range(1,8):
        assert wn.cell(r,c).value==wo.cell(r,c).value,(r,c,wn.cell(r,c).value,wo.cell(r,c).value)
# check first and missing row locations
[(r, wn.cell(r,5).value, wn.cell(r,8).value) for r in [2,3,226]], len([1 for r in range(2,227) if wn.cell(r,8).value])
