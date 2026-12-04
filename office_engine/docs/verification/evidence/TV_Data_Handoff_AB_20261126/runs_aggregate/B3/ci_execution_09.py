data=j['dataset']
print(type(data), len(data))
for rec in data[:3]:
    print(rec.keys(), rec.get('record_id'), rec.get('fields',{}).keys(), rec.get('relations',{}).keys())
