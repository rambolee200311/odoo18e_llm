for t in data['dataset']['tables']:
    print(t.keys())
    print(t.get('name'), t.get('table_name'), t.get('id'))
