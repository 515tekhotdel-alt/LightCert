"""
Сервис для экспорта результатов в Word и Excel
"""

from typing import Dict, Any, List
from io import BytesIO
from docx import Document
from docx.shared import Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
import json
from pathlib import Path


class ExportService:
    """Сервис для экспорта результатов"""

    @staticmethod
    def _get_method_for_test(test_id: str, req_methods: List[str] = None) -> str:
        """Получает метод для показателя"""

        # Если метод уже есть в requirement, используем его
        if req_methods:
            return "; ".join(req_methods)

        # Иначе берем из method_mapping.json
        try:
            path = Path(__file__).parent.parent / "data" / "knowledge_base" / "method_mapping.json"
            if path.exists():
                with open(path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    mapping = data.get("mapping", {})
                    method_info = mapping.get(test_id, {})
                    methods_list = method_info.get("methods", [])
                    return "; ".join(methods_list) if methods_list else ""
        except Exception:
            return ""
        return ""

    @staticmethod
    def to_word(result_data: Dict[str, Any]) -> BytesIO:
        """
        Экспортирует результаты в Word (.docx) с таблицей
        Ширина колонок подстраивается под содержимое
        """
        doc = Document()

        # Заголовок
        title = doc.add_heading("Результаты экспертизы", 0)
        title.alignment = WD_ALIGN_PARAGRAPH.CENTER

        # Информация о продукции
        product = result_data.get("product", {})
        doc.add_heading("Основная информация", level=1)
        doc.add_paragraph(f"Продукция: {product.get('name', '')}")
        doc.add_paragraph(f"Группа: {product.get('group', '')}")
        doc.add_paragraph(f"Слой: {product.get('layer', '—')}")
        doc.add_paragraph(f"Материал: {product.get('material', '')}")

        cert = result_data.get("certification", {})
        doc.add_paragraph(f"Форма оценки: {cert.get('type', '')}")
        doc.add_paragraph(f"Среда испытаний: {cert.get('environment', '—')}")

        doc.add_paragraph("")

        # Требования с методами в виде таблицы
        requirements = result_data.get("requirements", {})

        category_names = {
            "biological": "Биологические показатели",
            "chemical": "Химические показатели",
            "mechanical": "Механические показатели",
            "other": "Прочие показатели"
        }

        for category, items in requirements.items():
            if not items:
                continue

            doc.add_heading(category_names.get(category, category), level=2)

            # Создаем таблицу (5 колонок)
            table = doc.add_table(rows=1, cols=5)

            # Автоподбор ширины
            table.autofit = True
            table.allow_autofit = True

            # Устанавливаем ширину колонок в процентах от общей ширины
            # Общая ширина 100%, распределяем по колонкам
            col_widths = {
                0: 5,    # № - 5%
                1: 30,   # Показатель - 30%
                2: 10,   # Единица - 10%
                3: 15,   # Норматив - 15%
                4: 40    # Метод - 40%
            }

            for col_idx, width_percent in col_widths.items():
                for cell in table.columns[col_idx].cells:
                    cell.width = Inches(width_percent * 6.5 / 100)

            # Заголовки
            header_cells = table.rows[0].cells
            headers = ["№", "Показатель", "Единица", "Норматив", "Метод"]
            for i, header in enumerate(headers):
                header_cells[i].text = header
                header_cells[i].paragraphs[0].runs[0].bold = True
                header_cells[i].paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER

            # Данные
            for idx, item in enumerate(items, 1):
                row_cells = table.add_row().cells

                row_cells[0].text = str(idx)
                row_cells[0].paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER

                row_cells[1].text = item.get('name', '')

                row_cells[2].text = item.get('unit', '—')
                row_cells[2].paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER

                row_cells[3].text = item.get('appendix', '—')
                row_cells[3].paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER

                test_id = item.get('id', '')
                req_methods = item.get('methods', []) if isinstance(item, dict) else []
                method = ExportService._get_method_for_test(test_id, req_methods)
                row_cells[4].text = method if method else '—'

            doc.add_paragraph("")

        # Примечания
        if result_data.get("notes"):
            doc.add_heading("Примечания", level=1)
            for note in result_data.get("notes", []):
                doc.add_paragraph(note, style='List Bullet')

        buffer = BytesIO()
        doc.save(buffer)
        buffer.seek(0)
        return buffer

    @staticmethod
    def to_excel(result_data: Dict[str, Any]) -> BytesIO:
        """
        Экспортирует результаты в Excel (.xlsx)
        """
        wb = Workbook()

        # Стили
        header_font_white = Font(bold=True, size=12, color="FFFFFF")
        header_fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
        border = Border(
            left=Side(style='thin'),
            right=Side(style='thin'),
            top=Side(style='thin'),
            bottom=Side(style='thin')
        )

        # Лист 1: Основная информация
        ws1 = wb.active
        ws1.title = "Основная информация"

        info = [
            ["Параметр", "Значение"],
            ["Продукция", result_data.get("product", {}).get("name", "")],
            ["Группа", result_data.get("product", {}).get("group", "")],
            ["Слой", result_data.get("product", {}).get("layer", "—")],
            ["Материал", result_data.get("product", {}).get("material", "")],
            ["Форма оценки", result_data.get("certification", {}).get("type", "")],
            ["Среда испытаний", result_data.get("certification", {}).get("environment", "—")]
        ]

        for row_idx, row_data in enumerate(info, 1):
            for col_idx, value in enumerate(row_data, 1):
                cell = ws1.cell(row=row_idx, column=col_idx, value=value)
                cell.border = border
                if row_idx == 1:
                    cell.font = header_font_white
                    cell.fill = header_fill
                    cell.alignment = Alignment(horizontal='center')
                else:
                    cell.alignment = Alignment(horizontal='left')

        ws1.column_dimensions['A'].width = 25
        ws1.column_dimensions['B'].width = 40

        # Лист 2: Требования
        ws2 = wb.create_sheet("Требования")

        headers = ["Категория", "Показатель", "Единица", "Норматив", "Среда", "Метод"]
        for col_idx, header in enumerate(headers, 1):
            cell = ws2.cell(row=1, column=col_idx, value=header)
            cell.font = header_font_white
            cell.fill = header_fill
            cell.border = border
            cell.alignment = Alignment(horizontal='center')

        row_idx = 2
        requirements = result_data.get("requirements", {})
        category_names = {
            "biological": "Биологические",
            "chemical": "Химические",
            "mechanical": "Механические",
            "other": "Прочие"
        }

        for category, items in requirements.items():
            for item in items:
                test_id = item.get('id', '')
                req_methods = item.get('methods', []) if isinstance(item, dict) else []
                method = ExportService._get_method_for_test(test_id, req_methods)

                ws2.cell(row=row_idx, column=1, value=category_names.get(category, category)).border = border
                ws2.cell(row=row_idx, column=2, value=item.get("name", "")).border = border
                ws2.cell(row=row_idx, column=3, value=item.get("unit", "")).border = border
                ws2.cell(row=row_idx, column=4, value=item.get("appendix", "")).border = border
                ws2.cell(row=row_idx, column=5, value=item.get("environment", "")).border = border
                ws2.cell(row=row_idx, column=6, value=method).border = border
                row_idx += 1

        ws2.column_dimensions['A'].width = 20
        ws2.column_dimensions['B'].width = 40
        ws2.column_dimensions['C'].width = 15
        ws2.column_dimensions['D'].width = 20
        ws2.column_dimensions['E'].width = 15
        ws2.column_dimensions['F'].width = 35

        # Лист 3: Примечания
        if result_data.get("notes"):
            ws3 = wb.create_sheet("Примечания")
            ws3.cell(row=1, column=1, value="Примечания").font = header_font_white
            ws3.cell(row=1, column=1).fill = header_fill
            ws3.cell(row=1, column=1).alignment = Alignment(horizontal='center')
            ws3.column_dimensions['A'].width = 80

            for idx, note in enumerate(result_data.get("notes", []), 2):
                ws3.cell(row=idx, column=1, value=note)
                ws3.cell(row=idx, column=1).alignment = Alignment(wrap_text=True)

        buffer = BytesIO()
        wb.save(buffer)
        buffer.seek(0)
        return buffer