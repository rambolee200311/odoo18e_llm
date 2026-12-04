path='/mnt/data/file-KGdvz9Q5ctXtdQWbhNBecK-dataset.json'
data=json.load(open(path))
type(data), (list(data.keys()) if isinstance(data,dict) else len(data))
