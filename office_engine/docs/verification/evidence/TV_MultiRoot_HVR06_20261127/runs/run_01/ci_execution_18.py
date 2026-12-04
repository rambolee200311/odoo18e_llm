import importlib.util
for m in ['xlsxwriter','openpyxl','pandas']:
    print(m, importlib.util.find_spec(m))
