"""
Скрипт для выгрузки всех показателей с методами в Excel
Используется для проверки правильности маппинга методов
"""

import json
import sys
from pathlib import Path
import pandas as pd

# Добавляем путь к проекту
sys.path.insert(0, str(Path(__file__).parent.parent))


def load_json(filename: str) -> dict:
    """Загружает JSON файл из папки knowledge_base"""
    path = Path(__file__).parent.parent / "src" / "data" / "knowledge_base" / filename
    if path.exists():
        with open(path, 'r', encoding='utf-8') as f:
            return json.load(f)
    return {}


def collect_all_tests_with_methods():
    """Собирает все показатели из test_reference.json и сопоставляет с методами"""

    # Загружаем справочник показателей
    test_reference = load_json("test_reference.json")
    tests = test_reference.get("tests", {})

    # Загружаем method_mapping
    method_mapping = load_json("method_mapping.json").get("mapping", {})

    # Загружаем material_rules для определения веществ по материалам
    material_rules = load_json("material_rules.json").get("materials", {})

    # Собираем данные
    results = []

    # 1. Проверяем все показатели из test_reference
    for test_id, test_data in tests.items():
        test_name = test_data.get("name", test_id)
        appendix = test_data.get("appendix", "")
        unit = test_data.get("unit", "")
        description = test_data.get("description", "")

        # Проверяем прямой маппинг
        direct_methods = method_mapping.get(test_id, {}).get("methods", [])

        # Проверяем, есть ли этот ID в method_mapping
        has_method = test_id in method_mapping

        results.append({
            "ID": test_id,
            "Показатель": test_name,
            "Приложение": appendix,
            "Единица": unit,
            "Методы": "; ".join(direct_methods) if direct_methods else "❌ НЕТ МЕТОДА",
            "Есть в method_mapping": "✅ Да" if has_method else "❌ Нет"
        })

    return results


def collect_material_specific_methods():
    """Собирает методы для конкретных материалов (из material_rules.json)"""

    method_mapping = load_json("method_mapping.json").get("mapping", {})
    material_rules = load_json("material_rules.json").get("materials", {})

    results = []

    for material_type, material_data in material_rules.items():
        material_name = material_data.get("name", material_type)

        # Химические вещества в водной среде
        substances_water = material_data.get("appendix_3", {}).get("substances", [])
        for substance in substances_water:
            substance_name = substance.get("name", "")
            water_norm = substance.get("water", None)

            # Ищем методы для этого вещества
            methods = []
            for mapping_id, mapping_data in method_mapping.items():
                if substance_name in mapping_data.get("table_names", []) and mapping_data.get("environment") == "water":
                    methods.extend(mapping_data.get("methods", []))

            results.append({
                "Материал": material_name,
                "Вещество": substance_name,
                "Среда": "Водная",
                "Норма": water_norm if water_norm is not None else "—",
                "Методы": "; ".join(set(methods)) if methods else "❌ НЕТ МЕТОДА",
                "ID в method_mapping": next((k for k, v in method_mapping.items()
                                             if substance_name in v.get("table_names", [])
                                             and v.get("environment") == "water"), "❌")
            })

        # Химические вещества в воздушной среде
        for substance in substances_water:
            substance_name = substance.get("name", "")
            air_norm = substance.get("air", None)

            if air_norm is not None:  # Если есть норма для воздушной среды
                methods = []
                for mapping_id, mapping_data in method_mapping.items():
                    if substance_name in mapping_data.get("table_names", []) and mapping_data.get(
                            "environment") == "air":
                        methods.extend(mapping_data.get("methods", []))

                results.append({
                    "Материал": material_name,
                    "Вещество": substance_name,
                    "Среда": "Воздушная",
                    "Норма": air_norm if air_norm is not None else "—",
                    "Методы": "; ".join(set(methods)) if methods else "❌ НЕТ МЕТОДА",
                    "ID в method_mapping": next((k for k, v in method_mapping.items()
                                                 if substance_name in v.get("table_names", [])
                                                 and v.get("environment") == "air"), "❌")
                })

    return results


def collect_volatile_substances():
    """Собирает летучие вещества из Приложения 4"""

    method_mapping = load_json("method_mapping.json").get("mapping", {})
    appendix_4 = load_json("appendix_4_rules.json")
    substances = appendix_4.get("substances", [])

    results = []

    for substance in substances:
        substance_name = substance.get("name", "")
        norm = substance.get("norm", "")

        # Ищем методы
        methods = []
        mapping_ids = []
        for mapping_id, mapping_data in method_mapping.items():
            if substance_name in mapping_data.get("table_names", []):
                methods.extend(mapping_data.get("methods", []))
                mapping_ids.append(mapping_id)

        results.append({
            "Вещество": substance_name,
            "Норма (мг/м³)": norm,
            "Методы": "; ".join(set(methods)) if methods else "❌ НЕТ МЕТОДА",
            "ID в method_mapping": "; ".join(set(mapping_ids)) if mapping_ids else "❌"
        })

    return results


def collect_method_mapping_summary():
    """Собирает сводку по всем записям в method_mapping.json"""

    method_mapping = load_json("method_mapping.json").get("mapping", {})

    results = []
    for mapping_id, mapping_data in method_mapping.items():
        results.append({
            "ID": mapping_id,
            "Имя в программе": mapping_data.get("program_name", ""),
            "Названия в таблице": "; ".join(mapping_data.get("table_names", [])),
            "Методы": "; ".join(mapping_data.get("methods", [])),
            "Среда": mapping_data.get("environment", "не указана") or "не указана"
        })

    return results


def export_to_excel():
    """Экспортирует все данные в Excel"""

    print("📊 Сбор данных...")

    # Собираем данные
    tests_data = collect_all_tests_with_methods()
    material_data = collect_material_specific_methods()
    volatile_data = collect_volatile_substances()
    mapping_summary = collect_method_mapping_summary()

    # Создаем папку для экспорта
    output_path = Path(__file__).parent.parent / "data" / "exports" / "methods_check.xlsx"
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with pd.ExcelWriter(output_path, engine='openpyxl') as writer:
        # Лист 1: Все показатели из test_reference
        df_tests = pd.DataFrame(tests_data)
        df_tests.to_excel(writer, sheet_name='Все показатели', index=False)

        # Лист 2: По материалам
        df_material = pd.DataFrame(material_data)
        df_material.to_excel(writer, sheet_name='По материалам', index=False)

        # Лист 3: Летучие вещества
        df_volatile = pd.DataFrame(volatile_data)
        df_volatile.to_excel(writer, sheet_name='Летучие вещества', index=False)

        # Лист 4: Сводка по method_mapping
        df_mapping = pd.DataFrame(mapping_summary)
        df_mapping.to_excel(writer, sheet_name='method_mapping сводка', index=False)

        # Лист 5: Только показатели без методов
        df_missing = df_tests[df_tests['Есть в method_mapping'] == '❌ Нет']
        if not df_missing.empty:
            df_missing.to_excel(writer, sheet_name='❌ Без методов', index=False)

        # Форматирование
        from openpyxl.styles import Font, PatternFill, Alignment
        for sheet_name in writer.sheets:
            worksheet = writer.sheets[sheet_name]

            # Автоширина колонок
            for column in worksheet.columns:
                max_length = 0
                column_letter = column[0].column_letter
                for cell in column:
                    try:
                        if cell.value:
                            max_length = max(max_length, len(str(cell.value)))
                    except:
                        pass
                adjusted_width = min(max_length + 2, 50)
                worksheet.column_dimensions[column_letter].width = adjusted_width

            # Заголовки
            header_font = Font(bold=True, color="FFFFFF")
            header_fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
            for cell in worksheet[1]:
                cell.font = header_font
                cell.fill = header_fill
                cell.alignment = Alignment(horizontal="center", vertical="center")

            # Выделение ошибок
            red_fill = PatternFill(start_color="FFC7CE", end_color="FFC7CE", fill_type="solid")
            for row in worksheet.iter_rows(min_row=2):
                for cell in row:
                    if cell.value and isinstance(cell.value, str) and "❌" in cell.value:
                        cell.fill = red_fill
                        cell.font = Font(color="FF0000", bold=True)

    print(f"✅ Файл создан: {output_path}")
    return output_path


if __name__ == "__main__":
    export_to_excel()