for i,r in enumerate(data['roots']):
    print('\nroot',i,r['root']['model'],r['root']['record_count'])
    print(r['root']['records'][0])
    for rel in r['relations']:
        print('REL',rel['key'],rel['parent_key'],rel['record_count'],rel['relation_model'])
        # find actual data? 
        print(rel.keys())
