for i,r in enumerate(data['roots']):
    print("ROOT",i,r['key'], type(r['root']), (r['root'].keys() if isinstance(r['root'],dict) else len(r['root'])))
    print("relations")
    for rel in r['relations']:
        print(rel)
        # maybe just first
        break
