"""只读检查 PVT Thread 的已提交消息与 Office 版本，不执行 Provider 或写操作。"""
import json
import os
import stat
from pathlib import Path
from odoo.tools import html2plaintext

ROOT=Path('office_engine/docs/verification/evidence/PVT_20261203').resolve()

def run(env):
    """以测试用户身份读取指定 Thread 已提交状态并保存本地证据。"""
    if env.cr.dbname != 'odoo18e_llm':
        raise RuntimeError('wrong db')
    u=env(user=2)
    ids=[int(x) for x in os.environ.get('PVT_THREAD_IDS','').split(',') if x.strip().isdigit()]
    out={'database':env.cr.dbname,'uid':u.uid,'used_sudo':False,'threads':[]}
    for tid in ids:
        t=u['llm.thread'].browse(tid).exists()
        if not t: continue
        msgs=u['mail.message'].search([('model','=','llm.thread'),('res_id','=',tid)],order='id')
        versions=u['office.workbook.version'].search([('thread_id','=',tid)],order='id')
        out['threads'].append({'thread_id':tid,'name':t.name,'messages':[{'id':m.id,'role':m.llm_role or None,'body':html2plaintext(m.body or '')[:1500],'is_error':bool(m.is_error),'body_json':m.body_json if isinstance(m.body_json,dict) else {}} for m in msgs],'versions':[{'id':v.id,'state':v.state,'validation_result':v.validation_result,'filename':v.filename,'sha256':v.output_sha256,'file_size':v.file_size,'provider_model':v.provider_model} for v in versions]})
    p=ROOT/'PVT_thread_inspection.json'
    p.write_text(json.dumps(out,ensure_ascii=False,indent=2,default=str)+'\n')
    os.chmod(p,stat.S_IRUSR|stat.S_IWUSR)
    print(json.dumps(out,ensure_ascii=False,indent=2,default=str))

run(env)
