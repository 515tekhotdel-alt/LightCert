"""
Скрипт для выгрузки ВСЕХ реальных показателей, которые программа выдает для разных материалов
Показывает полный список веществ и методов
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


def collect_all_real_indicators():
    """
    Собирает ВСЕ реальные показатели, которые программа может выдать
    """
    method_mapping = load_json("method_mapping.json").get("mapping", {})
    material_rules = load_json("material_rules.json").get("materials", {})
    appendix_4 = load_json("appendix_4_rules.json")
    test_reference = load_json("test_reference.json").get("tests", {})

    results = []

    # ============================================================
    # 1. Показатели из test_rules.json (базовые для всех слоев)
    # ============================================================
    test_rules = load_json("test_rules.json")
    rules = test_rules.get("rules", [])

    base_tests = set()
    for rule in rules:
        tests = rule.get("result", {}).get("tests", [])
        base_tests.update(tests)

    # Добавляем базовые показатели
    for test_id in base_tests:
        if test_id in test_reference:
            test_data = test_reference[test_id]
            method_info = method_mapping.get(test_id, {})
            methods = method_info.get("methods", [])

            results.append({
                "ID": test_id,
                "Показатель": test_data.get("name", test_id),
                "Категория": "Базовый (из test_rules)",
                "Среда": method_info.get("environment", "не указана") or "не указана",
                "Методы": "; ".join(methods) if methods else "❌ НЕТ МЕТОДА",
                "Источник": "test_rules.json"
            })

    # ============================================================
    # 2. Химические вещества для каждого материала (водная среда)
    # ============================================================
    for material_type, material_data in material_rules.items():
        material_name = material_data.get("name", material_type)

        substances_water = material_data.get("appendix_3", {}).get("substances", [])
        for substance in substances_water:
            substance_name = substance.get("name", "")
            water_norm = substance.get("water", None)

            # Ищем метод
            methods = []
            env = "водная"
            for mapping_id, mapping_data in method_mapping.items():
                if substance_name in mapping_data.get("table_names", []) and mapping_data.get("environment") == "water":
                    methods.extend(mapping_data.get("methods", []))

            # Находим ID
            mapping_id = next((k for k, v in method_mapping.items()
                               if substance_name in v.get("table_names", [])
                               and v.get("environment") == "water"), "❌ НЕТ ID")

            results.append({
                "ID": mapping_id,
                "Показатель": f"{substance_name} (водная среда)",
                "Категория": f"Материал: {material_name}",
                "Среда": "водная",
                "Методы": "; ".join(set(methods)) if methods else "❌ НЕТ МЕТОДА",
                "Источник": "material_rules.json"
            })

    # ============================================================
    # 3. Химические вещества для каждого материала (воздушная среда)
    # ============================================================
    for material_type, material_data in material_rules.items():
        material_name = material_data.get("name", material_type)

        substances_water = material_data.get("appendix_3", {}).get("substances", [])
        for substance in substances_water:
            substance_name = substance.get("name", "")
            air_norm = substance.get("air", None)

            if air_norm is not None:  # Если есть норма для воздушной среды
                methods = []
                for mapping_id, mapping_data in method_mapping.items():
                    if substance_name in mapping_data.get("table_names", []) and mapping_data.get(
                            "environment") == "air":
                        methods.extend(mapping_data.get("methods", []))

                mapping_id = next((k for k, v in method_mapping.items()
                                   if substance_name in v.get("table_names", [])
                                   and v.get("environment") == "air"), "❌ НЕТ ID")

                results.append({
                    "ID": mapping_id,
                    "Показатель": f"{substance_name} (воздушная среда)",
                    "Категория": f"Материал: {material_name}",
                    "Среда": "воздушная",
                    "Методы": "; ".join(set(methods)) if methods else "❌ НЕТ МЕТОДА",
                    "Источник": "material_rules.json"
                })

    # ============================================================
    # 4. Летучие вещества (Приложение 4) - только воздушная среда
    # ============================================================
    substances = appendix_4.get("substances", [])
    for substance in substances:
        substance_name = substance.get("name", "")
        norm = substance.get("norm", "")

        methods = []
        mapping_ids = []
        for mapping_id, mapping_data in method_mapping.items():
            if substance_name in mapping_data.get("table_names", []):
                methods.extend(mapping_data.get("methods", []))
                mapping_ids.append(mapping_id)

        results.append({
            "ID": "; ".join(set(mapping_ids)) if mapping_ids else "❌ НЕТ ID",
            "Показатель": f"{substance_name} (летучее, Приложение 4)",
            "Категория": "Летучие вещества",
            "Среда": "воздушная",
            "Методы": "; ".join(set(methods)) if methods else "❌ НЕТ МЕТОДА",
            "Источник": "appendix_4_rules.json"
        })

    # ============================================================
    # 5. Специфические показатели из test_reference (которые не вошли в test_rules)
    # ============================================================
    all_test_ids = set(test_reference.keys())
    used_ids = set(base_tests)
    unused_ids = all_test_ids - used_ids

    for test_id in unused_ids:
        if test_id not in [r["ID"] for r in results]:  # Избегаем дублей
            test_data = test_reference[test_id]
            method_info = method_mapping.get(test_id, {})
            methods = method_info.get("methods", [])

            results.append({
                "ID": test_id,
                "Показатель": test_data.get("name", test_id),
                "Категория": "Дополнительный (не в test_rules)",
                "Среда": method_info.get("environment", "не указана") or "не указана",
                "Методы": "; ".join(methods) if methods else "❌ НЕТ МЕТОДА",
                "Источник": "test_reference.json"
            })

    return results


def export_to_excel():
    """Экспортирует все показатели в Excel"""

    print("📊 Сбор всех реальных показателей...")

    # Собираем данные
    indicators = collect_all_real_indicators()

    # Создаем DataFrame
    df = pd.DataFrame(indicators)

    # Сортируем
    df = df.sort_values(["Категория", "Показатель"])

    # Создаем папку для экспорта
    output_path = Path(__file__).parent.parent / "data" / "exports" / "all_indicators.xlsx"
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with pd.ExcelWriter(output_path, engine='openpyxl') as writer:
        # Лист 1: Все показатели
        df.to_excel(writer, sheet_name='Все показатели', index=False)

        # Лист 2: Только без методов
        df_missing = df[df['Методы'] == '❌ НЕТ МЕТОДА']
        if not df_missing.empty:
            df_missing.to_excel(writer, sheet_name='❌ Без методов', index=False)

        # Лист 3: Только без ID
        df_no_id = df[df['ID'] == '❌ НЕТ ID']
        if not df_no_id.empty:
            df_no_id.to_excel(writer, sheet_name='❌ Без ID', index=False)

        # Лист 4: Сводка по категориям
        summary = df.groupby('Категория').agg({
            'Показатель': 'count',
            'Методы': lambda x: (x == '❌ НЕТ МЕТОДА').sum()
        }).reset_index()
        summary.columns = ['Категория', 'Всего показателей', 'Без методов']
        summary.to_excel(writer, sheet_name='Сводка', index=False)

        # Форматирование
        from openpyxl.styles import Font, PatternFill, Alignment
        for sheet_name in writer.sheets:
            worksheet = writer.sheets[sheet_name]

            # Автоширина
            for column in worksheet.columns:
                max_length = 0
                column_letter = column[0].column_letter
                for cell in column:
                    try:
                        if cell.value:
                            max_length = max(max_length, len(str(cell.value)))
                    except:
                        pass
                adjusted_width = min(max_length + 2, 60)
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
    print(f"📊 Всего показателей: {len(df)}")
    print(f"❌ Без методов: {(df['Методы'] == '❌ НЕТ МЕТОДА').sum()}")
    print(f"❌ Без ID: {(df['ID'] == '❌ НЕТ ID').sum()}")

    return output_path


if __name__ == "__main__":
    export_to_excel()