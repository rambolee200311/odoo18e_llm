ws.freeze_panes, ws.auto_filter.ref, {c:ws.column_dimensions[c].width for c in 'ABCDEFG'}, [ws.cell(1,c).style_id for c in range(1,8)]
