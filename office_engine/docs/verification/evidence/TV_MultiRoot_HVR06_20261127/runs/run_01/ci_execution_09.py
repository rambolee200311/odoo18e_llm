for ri,r in enumerate(data['roots']):
    root=r['root']
    print(ri, root['model'], root['record_count'], len(root['records']))
    print(root['records'][0])
