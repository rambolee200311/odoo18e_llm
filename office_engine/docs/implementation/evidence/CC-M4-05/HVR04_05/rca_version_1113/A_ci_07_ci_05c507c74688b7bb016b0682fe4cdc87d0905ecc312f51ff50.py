from openpyxl import load_workbook, Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.table import Table, TableStyleInfo
from datetime import datetime

carrier='/mnt/data/cdcdfdd441249e7a780827e014a6085c-input.xlsx'
carrier_hash=hashlib.sha256(open(carrier,'rb').read()).hexdigest()
print(carrier_hash, data['carrier_sha256'])
print(data['payload_sha256'], data['payload_bytes'])
