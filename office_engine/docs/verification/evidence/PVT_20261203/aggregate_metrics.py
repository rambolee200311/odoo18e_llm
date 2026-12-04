"""汇总本轮 PVT Provider 审计、运行轨迹及 Candidate usage；只读取证据文件。"""
import json, re, pathlib, collections
ROOT=pathlib.Path(__file__).resolve().parent
G=collections.defaultdict(lambda:{'threads':set(),'request_ids':set(),'request_submitted':0,'responses':0,'errors':0,'agent_input_tokens':0,'agent_output_tokens':0,'cached_input_tokens':0,'cache_write_tokens':0,'reasoning_tokens':0,'retriever_calls':0,'office_calls':0,'office_actions':collections.Counter(),'tool_calls':0,'elapsed_seconds':0.0,'elapsed_turns':0,'versions':{},'usage_records':set()})
def key_from_path(p):
 s=str(p.relative_to(ROOT));m=re.search(r'(PVT-\d{2})_(Luna|Sol)',s)
 if not m:return None
 return (m.group(1),m.group(2))
# Provider request/response audit is the source for per-request tokens and tool calls.
for p in ROOT.rglob('provider_sdk_audit.jsonl'):
 k=key_from_path(p)
 if not k:continue
 g=G[k]
 for line in p.read_text(encoding='utf-8').splitlines():
  try:x=json.loads(line)
  except Exception:continue
  if x.get('request_id'):g['request_ids'].add(x['request_id'])
  ev=x.get('event')
  if ev=='sdk_request_submitted':
   g['request_submitted']+=1
   for tid in x.get('thread_ids') or []:g['threads'].add(tid)
  elif ev=='provider_response_received':
   g['responses']+=1
   r=x.get('response') or {}; u=r.get('usage') or {}
   g['agent_input_tokens']+=int(u.get('prompt_tokens') or u.get('input_tokens') or 0)
   g['agent_output_tokens']+=int(u.get('completion_tokens') or u.get('output_tokens') or 0)
   details=u.get('prompt_tokens_details') or u.get('input_tokens_details') or {}
   g['cached_input_tokens']+=int(details.get('cached_tokens') or 0)
   g['cache_write_tokens']+=int(details.get('cache_write_tokens') or 0)
   outdetails=u.get('completion_tokens_details') or u.get('output_tokens_details') or {}
   g['reasoning_tokens']+=int(outdetails.get('reasoning_tokens') or 0)
   for c in (r.get('choices') or []):
    for tc in ((c.get('message') or {}).get('tool_calls') or []):
     g['tool_calls']+=1; name=((tc.get('function') or {}).get('name') or '')
     if name=='odoo_record_retriever':g['retriever_calls']+=1
     if name=='office':
      g['office_calls']+=1
      try:args=json.loads((tc.get('function') or {}).get('arguments') or '{}')
      except Exception:args={}
      g['office_actions'][args.get('action','unknown')]+=1
  elif ev in ('sdk_request_error','provider_error','sdk_stream_error'):
   g['errors']+=1
# Manifests carry unique Candidate versions and usage records, including Hosted CI usage.
for p in ROOT.rglob('run_manifest.json'):
 k=key_from_path(p)
 if not k:continue
 g=G[k]
 try:d=json.loads(p.read_text(encoding='utf-8'))
 except Exception:continue
 tid=d.get('thread_id')
 if tid:g['threads'].add(tid)
 for u in d.get('usage_records') or []:
  uid=u.get('call_uuid') or u.get('id')
  if uid:g['usage_records'].add(uid)
 for v in d.get('versions') or []:
  vid=v.get('version_id')
  if not vid:continue
  x={'version_id':vid,'state':v.get('state'),'sha256':v.get('sha256'),'filename':v.get('filename'),'provider_usage_json':v.get('provider_usage_json')}
  g['versions'][vid]=x
# Each run trace records only turns executed by that harness invocation.
for p in ROOT.rglob('agent_run_trace.json'):
 k=key_from_path(p)
 if not k:continue
 try:d=json.loads(p.read_text(encoding='utf-8'))
 except Exception:continue
 g=G[k]
 if d.get('thread_id'):g['threads'].add(d['thread_id'])
 for t in d.get('turns') or []:
  g['elapsed_seconds']+=float(t.get('elapsed_seconds') or 0);g['elapsed_turns']+=1
# Include interrupted PVT-07 Luna Thread even though no final run manifest/trace was written.
p=ROOT/'PVT-07_Luna/request_context.json'
if p.exists():
 d=json.loads(p.read_text());G[('PVT-07','Luna')]['threads'].add(d.get('thread_id'))
# Render compact machine-readable table.
rows=[]
for (pvt,model),g in sorted(G.items()):
 ci_in=ci_out=ci_reason=ci_total=0;ci_versions=[]
 for vid,v in sorted(g['versions'].items()):
  try:u=json.loads(v['provider_usage_json'] or '{}')
  except Exception:u={}
  if u:
   ci_in+=int(u.get('input_tokens') or 0);ci_out+=int(u.get('output_tokens') or 0);ci_reason+=int(u.get('reasoning_tokens') or 0);ci_total+=int(u.get('total_tokens') or 0);ci_versions.append(vid)
 rows.append({'pvt':pvt,'model':model,'threads':sorted(g['threads']),'agent_provider_requests':len(g['request_ids']) or g['request_submitted'],'responses':g['responses'],'request_errors':g['errors'],'agent_input_tokens':g['agent_input_tokens'],'agent_output_tokens':g['agent_output_tokens'],'agent_cached_input_tokens':g['cached_input_tokens'],'agent_cache_write_tokens':g['cache_write_tokens'],'agent_reasoning_tokens':g['reasoning_tokens'],'retriever_calls':g['retriever_calls'],'office_calls':g['office_calls'],'office_actions':dict(g['office_actions']),'tool_calls':g['tool_calls'],'elapsed_provider_turn_seconds':round(g['elapsed_seconds'],3),'elapsed_turns':g['elapsed_turns'],'hosted_ci_versions':ci_versions,'hosted_ci_input_tokens':ci_in if ci_versions else None,'hosted_ci_output_tokens':ci_out if ci_versions else None,'hosted_ci_reasoning_tokens':ci_reason if ci_versions else None,'hosted_ci_total_tokens':ci_total if ci_versions else None,'candidate_versions':[{k:v[k] for k in ('version_id','state','filename','sha256')} for v in g['versions'].values()]})
out=ROOT/'metrics_summary.json';out.write_text(json.dumps({'source':'provider_sdk_audit.jsonl, run_manifest.json, agent_run_trace.json','api_cost':'UNKNOWN (not present in evidence)','hosted_ci_cost':'UNKNOWN (not present in evidence)','rows':rows},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
for r in rows:print(json.dumps(r,ensure_ascii=False))
print('saved',out)
