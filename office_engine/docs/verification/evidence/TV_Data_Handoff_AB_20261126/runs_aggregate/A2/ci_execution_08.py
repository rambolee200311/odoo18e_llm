for t in data['dataset']['tables']:
    print('\nTABLE',t['name'], 'source type', type(t['source']))
    print('columns', t['columns'])
    print('source sample', str(t['source'])[:500])
