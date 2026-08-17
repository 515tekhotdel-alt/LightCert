"""
Скрипт для выгрузки текущих методов в Excel для ручного редактирования
Экспортирует:
1. Все ID показателей из test_reference.json
2. Сопоставленные методы из method_mapping.json
3. Пустые строки для добавления новых методов
"""

import json
import csv
import sys
from pathlib import Path
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, PatternFill, Border, Side

PROJECT_ROOT = Path(__file__).parent.parent

# Пути к файлам
TEST_REF_PATH = PROJECT_ROOT / "src" / "data" / "knowledge_base" / "test_reference.json"
METHOD_MAPPING_PATH = PROJECT_ROOT / "src" / "data" / "knowledge_base" / "method_mapping.json"
OUTPUT_PATH = PROJECT_ROOT / "data" / "methods_export.xlsx"


def load_test_reference() -> dict:
    """Загружает test_reference.json"""
    with open(TEST_REF_PATH, 'r', encoding='utf-8') as f:
        data = json.load(f)
        return data.get("tests", {})


def load_method_mapping() -> dict:
    """Загружает method_mapping.json"""
    with open(METHOD_MAPPING_PATH, 'r', encoding='utf-8') as f:
        data = json.load(f)
        return data.get("mapping", {})


def export_to_excel(tests: dict, mapping: dict, output_path: Path):
    """Экспортирует данные в Excel"""
    wb = Workbook()

    # Стили
    header_fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
    header_font = Font(bold=True, size=11, color="FFFFFF")
    border = Border(
        left=Side(style='thin'),
        right=Side(style='thin'),
        top=Side(style='thin'),
        bottom=Side(style='thin')
    )

    # Лист 1: Все показатели
    ws1 = wb.active
    ws1.title = "Показатели и методы"

    # Заголовки
    headers = [
        "ID (не менять)",
        "Название показателя",
        "Приложение",
        "Среда (water/air/null)",
        "Методы (через точку с запятой)",
        "Примечание"
    ]
    for col_idx, header in enumerate(headers, 1):
        cell = ws1.cell(row=1, column=col_idx, value=header)
        cell.font = header_font
        cell.fill = header_fill
        cell.border = border
        cell.alignment = Alignment(horizontal='center')

    # Заполняем данными
    row_idx = 2
    for test_id, test_data in sorted(tests.items()):
        # Определяем среду
        env = test_data.get("environment", "")
        if env and hasattr(env, 'value'):
            env = env.value
        elif isinstance(env, str):
            env = env
        else:
            env = ""

        # Получаем методы из маппинга
        method_info = mapping.get(test_id, {})
        methods = method_info.get("methods", [])
        methods_str = "; ".join(methods) if methods else ""

        # Название показателя
        name = test_data.get("name", test_id)

        # Приложение
        appendix = test_data.get("appendix", "")

        ws1.cell(row=row_idx, column=1, value=test_id).border = border
        ws1.cell(row=row_idx, column=2, value=name).border = border
        ws1.cell(row=row_idx, column=3, value=appendix).border = border
        ws1.cell(row=row_idx, column=4, value=env).border = border
        ws1.cell(row=row_idx, column=5, value=methods_str).border = border
        ws1.cell(row=row_idx, column=6, value="").border = border  # Пустое поле для примечаний

        row_idx += 1

    # Настройка ширины колонок
    ws1.column_dimensions['A'].width = 25
    ws1.column_dimensions['B'].width = 40
    ws1.column_dimensions['C'].width = 12
    ws1.column_dimensions['D'].width = 15
    ws1.column_dimensions['E'].width = 60
    ws1.column_dimensions['F'].width = 30

    # Лист 2: Только ID без методов (для быстрого добавления)
    ws2 = wb.create_sheet("Требуется добавить методы")

    # Заголовки
    for col_idx, header in enumerate(["ID", "Название", "Приложение", "Методы (добавьте)"], 1):
        cell = ws2.cell(row=1, column=col_idx, value=header)
        cell.font = header_font
        cell.fill = header_fill
        cell.border = border
        cell.alignment = Alignment(horizontal='center')

    row_idx = 2
    for test_id, test_data in sorted(tests.items()):
        method_info = mapping.get(test_id, {})
        methods = method_info.get("methods", [])

        # Если методов нет или они пустые
        if not methods or (len(methods) == 1 and not methods[0]):
            name = test_data.get("name", test_id)
            appendix = test_data.get("appendix", "")

            ws2.cell(row=row_idx, column=1, value=test_id).border = border
            ws2.cell(row=row_idx, column=2, value=name).border = border
            ws2.cell(row=row_idx, column=3, value=appendix).border = border
            ws2.cell(row=row_idx, column=4, value="").border = border  # Пустое поле для метода

            row_idx += 1

    ws2.column_dimensions['A'].width = 25
    ws2.column_dimensions['B'].width = 40
    ws2.column_dimensions['C'].width = 12
    ws2.column_dimensions['D'].width = 60

    # Лист 3: Статистика
    ws3 = wb.create_sheet("Статистика")
    ws3.cell(row=1, column=1, value="Статистика методов").font = Font(bold=True, size=14)

    stats = [
        ["Всего показателей", len(tests)],
        ["Показателей с методами", len([t for t in mapping if mapping[t].get("methods")])],
        ["Показателей без методов", len([t for t in tests if t not in mapping or not mapping[t].get("methods")])],
        [""],
        ["Список ID без методов:"],
    ]

    row_idx = 3
    for test_id in sorted(tests.keys()):
        if test_id not in mapping or not mapping[test_id].get("methods"):
            stats.append([test_id, tests[test_id].get("name", "")])

    for row_data in stats:
        for col_idx, value in enumerate(row_data, 1):
            ws3.cell(row=row_idx, column=col_idx, value=value)
        row_idx += 1

    ws3.column_dimensions['A'].width = 30
    ws3.column_dimensions['B'].width = 40

    # Сохраняем
    wb.save(output_path)
    print(f"✅ Экспорт выполнен: {output_path}")
    print(f"   Всего показателей: {len(tests)}")
    print(f"   С методами: {len([t for t in mapping if mapping[t].get('methods')])}")
    print(f"   Без методов: {len([t for t in tests if t not in mapping or not mapping[t].get('methods')])}")
    print(f"\n📋 Открой файл и заполни методы в колонке 'Методы (через точку с запятой)'")
    print(f"   Затем запусти scripts/import_methods_from_excel.py для загрузки")


if __name__ == "__main__":
    print("=" * 60)
    print("ЭКСПОРТ МЕТОДОВ В EXCEL")
    print("=" * 60)

    if not TEST_REF_PATH.exists():
        print(f"❌ Файл не найден: {TEST_REF_PATH}")
        sys.exit(1)

    tests = load_test_reference()
    mapping = load_method_mapping()

    print(f"📖 Загружено {len(tests)} показателей")
    print(f"📖 Загружено {len(mapping)} сопоставлений")
    print()

    export_to_excel(tests, mapping, OUTPUT_PATH)