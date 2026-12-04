refs=sorted(set(x[0]['reference'] for x in ins+outs))
for kw in ['service','test','测试','服务','SAMPLE','sample']:
    print(kw,[r for r in refs if kw.lower() in r.lower()][:50])
print(len(refs), refs[:30])
