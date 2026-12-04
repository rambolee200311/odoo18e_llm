from artifact_tool import Blob, SpreadsheetFile
wb = SpreadsheetFile.import_xlsx(Blob.load('/mnt/data/d021a8ba5ac3f2ee229951c96fe6d3dd-input.xlsx'))
print(wb.inspect({"kind":"sheet","include":"id,name"}).ndjson)
