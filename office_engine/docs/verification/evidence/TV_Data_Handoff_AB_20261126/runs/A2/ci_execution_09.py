print(data['dataset']['tables'].keys())
print(data['dataset']['root'])
print(type(data['dataset']['relations']))
print(data['dataset']['relations'][:5] if isinstance(data['dataset']['relations'],list) else data['dataset']['relations'])
