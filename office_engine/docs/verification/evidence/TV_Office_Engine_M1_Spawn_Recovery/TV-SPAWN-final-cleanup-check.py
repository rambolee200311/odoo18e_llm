"""本脚本或辅助模块用于 Office Engine 项目证据目录中的 `TV-SPAWN-final-cleanup-check` 检查、测试或结果整理。"""
import json
checks=[]
for request_uuid in ('40dd56ed-ec37-4b7a-8812-549aa23ac44e','d8c5b6aa-3484-41da-a7a5-b297f0565c41'):
    filename='TV-SPAWN-RECOVERY-'+request_uuid+'.xlsx'
    checks.append({'request_uuid':request_uuid,'request_count':env['office.document.request'].search_count([('request_uuid','=',request_uuid)]),'attachment_count':env['ir.attachment'].search_count([('name','=',filename)])})
print(json.dumps({'database':env.cr.dbname,'fresh_shell':True,'checks':checks},ensure_ascii=False))
