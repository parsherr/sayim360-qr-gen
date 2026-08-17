import openpyxl


COLUMNS = ["Firma", "KAT", "Mahal", "BarkodNo", "MalzemeCinsi", "Marka", "Model", "SeriNo", "Renk", "Adet"]
QR_FIELDS = ["Firma", "KAT", "Mahal", "BarkodNo", "MalzemeCinsi", "Marka", "Model", "SeriNo", "Renk"]


class ExcelLoadError(Exception):
    pass


def _build_qr_text(row: dict) -> str:
    lines = [
        f"FİRMA: {row.get('Firma', '')}",
        f"KAT: {row.get('KAT', '')}",
        f"Mahal: {row.get('Mahal', '')}",
        f"BarkodNo: {row.get('BarkodNo', '')}",
        f"MalzemeCinsi: {row.get('MalzemeCinsi', '')}",
        f"Marka: {row.get('Marka', '')}",
        f"Model: {row.get('Model', '')}",
        f"SeriNo: {row.get('SeriNo', '')}",
        f"Renk: {row.get('Renk', '')}",
    ]
    return "\n".join(lines)


class ExcelReader:
    def __init__(self):
        self._rows: list[dict] = []
        self._filepath: str = ""

    def load(self, filepath: str) -> None:
        try:
            # data_only=True: formül yerine hesaplanmış değeri oku (K sütunu için)
            wb = openpyxl.load_workbook(filepath, read_only=True, data_only=True)
        except Exception as e:
            raise ExcelLoadError(f"Excel dosyası açılamadı: {filepath}\n{e}")

        if "Demirbas_Etiket_Listesi" not in wb.sheetnames:
            wb.close()
            raise ExcelLoadError("'Demirbas_Etiket_Listesi' sayfası bulunamadı.")

        ws = wb["Demirbas_Etiket_Listesi"]
        rows_iter = ws.iter_rows(min_row=1)

        # Read header row
        try:
            header_cells = next(rows_iter)
        except StopIteration:
            wb.close()
            raise ExcelLoadError("Excel dosyası boş.")

        header = [str(cell.value).strip() if cell.value is not None else "" for cell in header_cells]
        col_index = {name: idx for idx, name in enumerate(header) if name}

        self._rows = []
        for row_num, row_cells in enumerate(rows_iter, start=2):
            values = [cell.value for cell in row_cells]

            def get(col_name: str) -> str:
                idx = col_index.get(col_name)
                if idx is None or idx >= len(values):
                    return ""
                v = values[idx]
                if v is None:
                    return ""
                return str(v).strip()

            record = {col: get(col) for col in COLUMNS}
            record["_row_num"] = row_num
            record["QR_Metni"] = _build_qr_text(record)

            # Validate UTF-8 encoding
            try:
                record["QR_Metni"].encode("utf-8")
            except UnicodeEncodeError as e:
                record["_error"] = f"UTF-8 encode hatası: {e}"
            else:
                record["_error"] = ""

            # Validate required fields
            if not record.get("BarkodNo"):
                record["_error"] = "BarkodNo boş"
            elif not record.get("Firma"):
                if not record["_error"]:
                    record["_error"] = "Firma adı boş"

            self._rows.append(record)

        wb.close()
        self._filepath = filepath

    def get_rows(self):
        return iter(self._rows)

    @property
    def row_count(self) -> int:
        return len(self._rows)

    @property
    def filepath(self) -> str:
        return self._filepath