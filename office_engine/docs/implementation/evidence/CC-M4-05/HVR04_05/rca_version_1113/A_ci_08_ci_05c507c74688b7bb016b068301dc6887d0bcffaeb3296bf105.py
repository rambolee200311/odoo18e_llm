candidates={}
for objname,obj in [('dataset',data['dataset']),('provider_projection',data['provider_projection']),('root_rows',data['provider_projection']['root_rows'])]:
    for sort in [True,False]:
        for sep in [(',', ':'), (', ', ': ')]:
            bb=json.dumps(obj, ensure_ascii=False, sort_keys=sort, separators=sep).encode()
            candidates[(objname,sort,sep)]=(len(bb),hashlib.sha256(bb).hexdigest())
[(k,v) for k,v in candidates.items() if v[0]==data['payload_bytes'] or v[1]==data['payload_sha256']]
