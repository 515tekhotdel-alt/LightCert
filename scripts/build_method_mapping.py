"""
Скрипт для сопоставления показателей из Excel-таблицы с ID в программе
Читает methods_table.csv и создаёт method_mapping.json
"""

import csv
import json
import sys
from pathlib import Path
from typing import Dict, List, Optional

print("=" * 60)
print("ЗАПУСК СКРИПТА build_method_mapping.py")
print("=" * 60)

# Пути к файлам
PROJECT_ROOT = Path(__file__).parent.parent
CSV_PATH = PROJECT_ROOT / "data" / "methods_table.csv"
OUTPUT_PATH = PROJECT_ROOT / "src" / "data" / "knowledge_base" / "method_mapping.json"

print(f"PROJECT_ROOT: {PROJECT_ROOT}")
print(f"CSV_PATH: {CSV_PATH}")
print(f"CSV_PATH exists: {CSV_PATH.exists()}")
print(f"OUTPUT_PATH: {OUTPUT_PATH}")

# ============================================================
# СЛОВАРЬ СОПОСТАВЛЕНИЯ НАЗВАНИЙ
# ============================================================
NAME_MAPPING = {
    # ===== БИОЛОГИЧЕСКИЕ И ФИЗИЧЕСКИЕ =====
    "hygroscopicity": ["Гигроскопичность"],
    "air_permeability": ["Воздухопроницаемость"],
    "electrostatic_field": ["Уровень напряженности электростатического поля на поверхности изделия"],
    "odor_intensity": ["Интенсивность запаха", "Запах"],
    "toxicity_index_water": ["Индекс токсичности"],
    "toxicity_index_air": ["Индекс токсичности"],
    "water_absorption": ["Водопоглощение"],
    "capillarity": ["Капиллярность"],

    # ===== УСТОЙЧИВОСТЬ ОКРАСКИ =====
    "color_fastness_sweat": ["Устойчивость окраски к поту", "Устойчивость окраски к «поту»"],
    "color_fastness_water": ["Устойчивость окраски к дистиллированной воде"],
    "color_fastness_washing": ["Устойчивость окраски к стирке"],
    "color_fastness_dry": ["Устойчивость окраски к сухому трению"],
    "color_fastness_wet": ["Устойчивость окраски к мокрому трению"],
    "color_fastness_sea_water": ["Устойчивость окраски к морской воде"],

    # ===== ФОРМАЛЬДЕГИД =====
    "formaldehyde_75": ["Содержание свободного формальдегида", "Формальдегид", "Массовая доля свободного формальдегида"],
    "formaldehyde_300": ["Содержание свободного формальдегида", "Формальдегид", "Массовая доля свободного формальдегида"],

    # ===== ХИМИЧЕСКИЕ (общие) =====
    "chemical_water_environment": [],
    "chemical_air_environment": [],
    "volatile_substances": [],

    # ===== ХИМИЧЕСКИЕ ВЕЩЕСТВА (водная среда) =====
    "chemical_water_acetaldehyde": ["Ацетальдегид"],
    "chemical_water_acetone": ["Ацетон"],
    "chemical_water_benzene": ["Бензол"],
    "chemical_water_toluene": ["Толуол"],
    "chemical_water_dimethylterephthalate": ["Диметилтерефталат"],
    "chemical_water_caprolactam": ["Е-капролактам"],
    "chemical_water_hexamethylenediamine": ["Гексаметилендиамин"],
    "chemical_water_ethylene_glycol": ["Этиленгликоль"],
    "chemical_water_acrylonitrile": ["Акрилонитрил"],
    "chemical_water_dimethylformamide": ["Диметилформамид"],
    "chemical_water_vinyl_acetate": ["Винилацетат"],
    "chemical_water_dibutyl_phthalate": ["Дибутилфталат"],
    "chemical_water_dioctyl_phthalate": ["Диоктилфталат"],
    "chemical_water_thiuram": ["Тиурам Е"],

    # ===== ХИМИЧЕСКИЕ ВЕЩЕСТВА (воздушная среда) =====
    "volatile_air_acetaldehyde": ["Ацетальдегид"],
    "volatile_air_acetone": ["Ацетон"],
    "volatile_air_benzene": ["Бензол"],
    "volatile_air_toluene": ["Толуол"],
    "volatile_air_vinyl_acetate": ["Винилацетат"],
    "volatile_air_xylenes": ["Ксилолы", "Ксилолы (смесь изомеров)"],
    "volatile_air_methyl_acrylate": ["Метилакрилат"],
    "volatile_air_methyl_methacrylate": ["Метилметакрилат"],
    "volatile_air_butyl_alcohol": ["Спирт бутиловый"],
    "volatile_air_methyl_alcohol": ["Спирт метиловый"],
    "volatile_air_styrene": ["Стирол"],
    "volatile_air_phenol": ["Фенол"],
    "volatile_air_vinyl_chloride": ["Винилхлорид"],
    "volatile_air_dibutyl_phthalate": ["Дибутилфталат"],
    "volatile_air_dimethylterephthalate": ["Диметилтерефталат"],
    "volatile_air_dioctyl_phthalate": ["Диоктилфталат"],
    "volatile_air_caprolactam": ["Е-капролактам"],
    "volatile_air_hexamethylenediamine": ["Гексаметилендиамин"],
    "volatile_air_ethylene_glycol": ["Этиленгликоль"],

    # ===== ЛЕТУЧИЕ ВЕЩЕСТВА (русские названия) =====
    "volatile_метилакрилат": ["Метилакрилат"],
    "volatile_метилметакрилат": ["Метилметакрилат"],
    "volatile_стирол": ["Стирол"],
    "volatile_ксилолы_(смесь_изомеров)": ["Ксилолы", "Ксилолы (смесь изомеров)"],
    "volatile_винилацетат": ["Винилацетат"],
    "volatile_спирт_метиловый": ["Спирт метиловый"],
    "volatile_спирт_бутиловый": ["Спирт бутиловый"],
    "volatile_фенол": ["Фенол"],
    "volatile_толуол": ["Толуол"],
    "volatile_ацетальдегид": ["Ацетальдегид"],

    # ===== ТЯЖЕЛЫЕ МЕТАЛЛЫ (водная среда) =====
    "heavy_metals_cobalt": ["Кобальт", "Кобальт (Co)"],
    "heavy_metals_copper": ["Медь", "Медь (Cu)"],
    "heavy_metals_arsenic": ["Мышьяк", "Мышьяк (As)"],
    "heavy_metals_nickel": ["Никель", "Никель (Ni)"],
    "heavy_metals_chromium": ["Общий хром", "Общий хром (Cr)", "Хром", "Хром (Cr)"],
    "heavy_metals_lead": ["Свинец", "Свинец (Pb)"],
    "heavy_metals_cadmium": ["Кадмий", "Кадмий (Cd)"],
    "heavy_metals_mercury": ["Ртуть", "Ртуть (Hg)"],
    "heavy_metals_zinc": ["Цинк", "Цинк (Zn)"],

    # ===== ОБУВЬ =====
    "sole_attachment_strength": ["Прочность крепления подошвы", "Прочность крепления деталей низа"],
    "heel_attachment_strength": ["Прочность крепления каблука"],
    "sole_bending_resistance": ["Стойкость подошвы к многократному изгибу"],
    "sole_impact_strength": ["Ударная прочность подошвы"],
    "footwear_flexibility": ["Гибкость обуви"],
    "waterproof": ["Водонепроницаемость"],

    # ===== КОЖА И МЕХ =====
    "chromium_vi": ["Массовая доля водовымываемого хрома", "Содержание водовымываемого хрома"],
    "free_sulfuric_acid": ["Массовая доля свободной серной кислоты"],
    "fur_ph": ["PH водной вытяжки кожевой ткани", "pH водной вытяжки кожевой ткани"],
    "fur_heat_resistance": ["Температура сваривания кожевой ткани меха"],

    # ===== МАРКИРОВКА =====
    "composition_check": ["Состав сырья", "Состав сырья и соответствие фактического процентного состава сырья, указанному в маркировке"],
}


ENVIRONMENT_MAP = {
    "водная": "water",
    "воздушная": "air",
    "-": None,
    "": None
}


def parse_csv(file_path: Path) -> List[Dict[str, str]]:
    """Читает CSV-файл и возвращает список строк"""
    print(f"📖 Чтение CSV: {file_path}")
    rows = []
    with open(file_path, 'r', encoding='utf-8-sig') as f:
        reader = csv.DictReader(f, delimiter=';')
        for row in reader:
            normalized = {}
            for key, value in row.items():
                if key is None:
                    continue
                key_clean = key.strip()
                value_clean = value.strip() if value else ""
                if key_clean in ["№", "пп", "№ п/п", "Номер"]:
                    normalized["number"] = value_clean
                elif "показател" in key_clean.lower() or "наименован" in key_clean.lower():
                    normalized["name"] = value_clean
                elif "сред" in key_clean.lower():
                    normalized["environment"] = value_clean
                elif "метод" in key_clean.lower():
                    normalized["method"] = value_clean
                else:
                    normalized[key_clean] = value_clean
            if normalized.get("name"):
                rows.append(normalized)
    print(f"✅ Найдено {len(rows)} строк в CSV")
    return rows


def find_matching_id(name: str, environment: str) -> Optional[str]:
    """
    Находит ID в программе по названию и среде
    """
    name_lower = name.lower()
    env = ENVIRONMENT_MAP.get(environment.lower(), None)

    if env == "water":
        suffix = "water"
    elif env == "air":
        suffix = "air"
    else:
        suffix = None

    # Перебираем все ID и их возможные названия
    for program_id, table_names in NAME_MAPPING.items():
        for table_name in table_names:
            if not table_name:
                continue
            # Проверяем полное совпадение или вхождение
            if table_name.lower() == name_lower or name_lower in table_name.lower() or table_name.lower() in name_lower:
                # Если среда указана, проверяем соответствие
                if suffix:
                    if suffix in program_id:
                        return program_id
                else:
                    return program_id

    # Если не нашли, пробуем поискать по части названия (для длинных)
    for program_id, table_names in NAME_MAPPING.items():
        for table_name in table_names:
            if not table_name:
                continue
            if len(name) > 5 and table_name.lower() in name_lower:
                if suffix:
                    if suffix in program_id:
                        return program_id
                else:
                    return program_id

    return None


def build_mapping(csv_path: Path, output_path: Path) -> Dict:
    """
    Основная функция: читает CSV, сопоставляет и создаёт JSON
    """
    print("\n" + "=" * 60)
    print("НАЧАЛО ПОСТРОЕНИЯ МАППИНГА")
    print("=" * 60)

    rows = parse_csv(csv_path)

    mapping_result = {}
    not_found = []
    found_count = 0

    for row in rows:
        name = row.get("name", "").strip()
        environment = row.get("environment", "-").strip()
        method = row.get("method", "").strip()

        if not name:
            continue

        program_id = find_matching_id(name, environment)

        if program_id:
            found_count += 1
            if program_id not in mapping_result:
                mapping_result[program_id] = {
                    "program_name": program_id,
                    "table_names": [],
                    "methods": [],
                    "environment": ENVIRONMENT_MAP.get(environment.lower(), None)
                }

            if name not in mapping_result[program_id]["table_names"]:
                mapping_result[program_id]["table_names"].append(name)

            if method and method not in mapping_result[program_id]["methods"]:
                mapping_result[program_id]["methods"].append(method)
        else:
            not_found.append({"name": name, "environment": environment, "method": method})

    print(f"\n📊 Статистика:")
    print(f"   Найдено сопоставлений: {found_count}")
    print(f"   Не сопоставлено: {len(not_found)}")
    print(f"   Уникальных ID: {len(mapping_result)}")

    sorted_result = dict(sorted(mapping_result.items()))

    output_data = {
        "version": "1.0.0",
        "description": "Сопоставление ID показателей программы с названиями из таблицы методов",
        "last_updated": "2026-08-10",
        "mapping": sorted_result
    }

    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(output_data, f, ensure_ascii=False, indent=2)

    print(f"\n✅ Результат сохранён: {output_path}")

    if not_found:
        print(f"\n⚠️ НЕ СОПОСТАВЛЕНО ({len(not_found)}):")
        # Группируем по типу
        textile = []
        metals = []
        other = []
        for item in not_found:
            if "Кадмий" in item["name"] or "Кобальт" in item["name"] or "Медь" in item["name"] or "Мышьяк" in item["name"] or "Никель" in item["name"] or "Свинец" in item["name"] or "Ртуть" in item["name"] or "Цинк" in item["name"] or "Хром" in item["name"]:
                metals.append(item)
            elif "идентификац" in item["name"].lower() or "внешний вид" in item["name"].lower() or "дефект" in item["name"].lower() or "миграция" in item["name"].lower() or "привкус" in item["name"].lower() or "сколов" in item["name"].lower():
                other.append(item)
            else:
                textile.append(item)

        if metals:
            print(f"\n   🟡 ТЯЖЕЛЫЕ МЕТАЛЛЫ ({len(metals)}):")
            for item in metals[:10]:
                print(f"      - {item['name']} ({item['environment']})")
            if len(metals) > 10:
                print(f"      ... и ещё {len(metals) - 10}")

        if textile:
            print(f"\n   🔵 ТЕКСТИЛЬ ({len(textile)}):")
            for item in textile[:10]:
                print(f"      - {item['name']} ({item['environment']})")
            if len(textile) > 10:
                print(f"      ... и ещё {len(textile) - 10}")

        if other:
            print(f"\n   ⚪ ДРУГОЕ (не относится к ТР ТС 017) ({len(other)}):")
            for item in other[:10]:
                print(f"      - {item['name']} ({item['environment']})")
            if len(other) > 10:
                print(f"      ... и ещё {len(other) - 10}")

    return output_data


if __name__ == "__main__":
    print(f"\n🔍 Проверка наличия CSV...")
    if not CSV_PATH.exists():
        print(f"❌ Файл не найден: {CSV_PATH}")
        print("   Убедись, что файл methods_table.csv сохранён в папке data/")
        sys.exit(1)

    print(f"✅ CSV найден!\n")
    build_mapping(CSV_PATH, OUTPUT_PATH)
    print("\n" + "=" * 60)
    print("СКРИПТ ЗАВЕРШЁН")
    print("=" * 60)