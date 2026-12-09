from pathlib import Path
from tempfile import NamedTemporaryFile
from threading import Lock

import openpyxl
from openpyxl.utils import get_column_letter

write_lock = Lock()


def append_to_excel(path, row_data):
    path = Path(path)
    with write_lock:
        try:
            workbook = openpyxl.load_workbook(path)
            sheet = workbook.active
        except FileNotFoundError:
            workbook = openpyxl.Workbook()
            sheet = workbook.active
            sheet.append(["Имя", "Телефон", "Адрес", "Дата"])

        try:
            sheet.append(row_data)
            for cell in sheet[sheet.max_row]:
                if isinstance(cell.value, str):
                    cell.data_type = "s"
                sheet.column_dimensions[get_column_letter(cell.column)].width = 25

            with NamedTemporaryFile(dir=path.parent, suffix=".xlsx", delete=False) as temporary:
                temporary_path = Path(temporary.name)
            try:
                workbook.save(temporary_path)
                temporary_path.replace(path)
            finally:
                temporary_path.unlink(missing_ok=True)
        finally:
            workbook.close()
