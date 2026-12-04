from artifact_tool import Blob, SpreadsheetFile
wb0=SpreadsheetFile.import_xlsx(Blob.load('/mnt/data/cdcdfdd441249e7a780827e014a6085c-input.xlsx'))
print(wb0.inspect({"kind":"sheet","include":"id,name"}).ndjson)
