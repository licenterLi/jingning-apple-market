from pathlib import Path
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.worksheet.datavalidation import DataValidation

ROOT = Path(__file__).resolve().parents[1]
path = ROOT / "data" / "admin" / "jingning_admin_master.xlsx"
path.parent.mkdir(parents=True, exist_ok=True)
wb = Workbook()
ws = wb.active; ws.title = "乡镇主表"
ws.append(["township_code", "township_name", "type", "status", "source_name", "source_url", "notes"])
ws.append([None, None, "town", "pending", None, None, "待核验；不可凭空补齐行政区"])
villages = wb.create_sheet("行政村主表")
villages.append(["township_code", "township_name", "village_code", "village_name", "type", "status", "source_name", "source_url", "longitude", "latitude", "geometry_file", "notes"])
villages.append([None, None, None, None, "administrative_village", "pending", None, None, None, None, None, "村界可留空；仅使用官方来源"])
aliases = wb.create_sheet("村庄别名")
aliases.append(["township_name", "village_name", "alias_name", "alias_type", "source_name", "source_url"])
aliases.append([None, None, None, "alternate", None, None])
sources = wb.create_sheet("数据来源")
sources.append(["source_name", "source_url", "publication_date", "collection_date", "verification_status", "notes"])
sources.append([None, None, None, None, "pending", None])
changes = wb.create_sheet("行政区划变更")
changes.append(["area_type", "area_code_or_id", "old_name", "new_name", "change_type", "effective_date", "source_name", "source_url", "notes"])
changes.append([None, None, None, None, None, None, None, None, None])
for sheet in wb.worksheets:
    sheet.freeze_panes = "A2"; sheet.auto_filter.ref = sheet.dimensions
    for cell in sheet[1]:
        cell.font = Font(bold=True, color="FFFFFF"); cell.fill = PatternFill("solid", fgColor="236B45"); cell.alignment = Alignment(vertical="center")
    for column in sheet.columns:
        letter = column[0].column_letter
        sheet.column_dimensions[letter].width = min(34, max(14, max(len(str(c.value or "")) for c in column) + 3))
    status_col = next((cell.column for cell in sheet[1] if cell.value == "status"), None)
    for cell in sheet[1]:
        if cell.value in {"township_code", "village_code", "area_code_or_id"}:
            for row in range(2,5001): sheet.cell(row,cell.column).number_format="@"
    if status_col:
        validation = DataValidation(type="list", formula1='"pending,verified,revoked"', allow_blank=False); sheet.add_data_validation(validation)
        validation.add(f"{sheet.cell(2,status_col).column_letter}2:{sheet.cell(5000,status_col).column_letter}5000")
wb.save(path)
print(path)
