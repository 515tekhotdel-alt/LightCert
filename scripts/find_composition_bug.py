"""
Скрипт для поиска ошибки в отображении методов composition_check
"""

import sys
import json
from pathlib import Path
from pprint import pprint

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.engine.rules_engine import RulesEngine
from src.engine.aggregator import ResultAggregator
from src.data.loader import KnowledgeBaseLoader


def find_bug():
    print("=" * 80)
    print("🔍 ПОИСК ОШИБКИ: composition_check методы")
    print("=" * 80)

    # Инициализация
    loader = KnowledgeBaseLoader()
    engine = RulesEngine(loader)
    aggregator = ResultAggregator()

    # Тестовый продукт
    product_data = {
        "name": "Свитер шерстяной",
        "material": "natural",
        "group": "textile",
        "layer": 1,
        "product_type": None,
        "auto_detected": False
    }

    print("\n📦 Продукт:", product_data["name"])
    print("-" * 80)

    # 1. Обработка через движок
    result = engine.process(product_data)

    print("\n📌 ШАГ 1: Проверяем result.requirements")
    print("-" * 80)

    comp_req = None
    for req in result.requirements:
        if req.id == "composition_check":
            comp_req = req
            break

    if comp_req:
        print(f"✅ composition_check найден")
        print(f"   ID: {comp_req.id}")
        print(f"   Name: {comp_req.name}")
        print(f"   hasattr methods: {hasattr(comp_req, 'methods')}")
        print(f"   req.methods: {comp_req.methods if hasattr(comp_req, 'methods') else 'НЕТ'}")
        print(
            f"   Количество методов: {len(comp_req.methods) if hasattr(comp_req, 'methods') and comp_req.methods else 0}")
        if comp_req.methods:
            print("\n   Методы из req.methods:")
            for i, m in enumerate(comp_req.methods, 1):
                print(f"   {i}. {m}")
    else:
        print("❌ composition_check НЕ НАЙДЕН")
        return

    # 2. Проверяем агрегатор
    print("\n" + "=" * 80)
    print("📌 ШАГ 2: Проверяем агрегатор (ResultAggregator)")
    print("-" * 80)

    aggregated = aggregator.aggregate(result)

    # Ищем composition_check в агрегированных данных
    reqs = aggregated.get("requirements", {})
    comp_found = None

    for category, items in reqs.items():
        for item in items:
            if item.get("id") == "composition_check":
                comp_found = item
                break
        if comp_found:
            break

    if comp_found:
        print(f"✅ composition_check найден в aggregated")
        print(f"   ID: {comp_found.get('id')}")
        print(f"   Name: {comp_found.get('name')}")
        print(f"   has 'methods': {'methods' in comp_found}")
        print(f"   comp_found.get('methods'): {comp_found.get('methods')}")
        print(f"   Количество методов: {len(comp_found.get('methods', []))}")
        if comp_found.get('methods'):
            print("\n   Методы из aggregated:")
            for i, m in enumerate(comp_found.get('methods', []), 1):
                print(f"   {i}. {m}")
        else:
            print("\n   ❌ В aggregated НЕТ методов в comp_found!")
    else:
        print("❌ composition_check НЕ НАЙДЕН в aggregated")
        return

    # 3. Проверяем method_mapping.json
    print("\n" + "=" * 80)
    print("📌 ШАГ 3: Проверяем method_mapping.json")
    print("-" * 80)

    mapping_path = Path(__file__).parent.parent / "src" / "data" / "knowledge_base" / "method_mapping.json"
    if mapping_path.exists():
        with open(mapping_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
            mapping = data.get("mapping", {})
            comp_mapping = mapping.get("composition_check", {})
            print(f"✅ method_mapping.json найден")
            print(f"   composition_check в mapping: {comp_mapping}")
            print(f"   methods из mapping: {comp_mapping.get('methods', [])}")
            print(f"   Количество методов в mapping: {len(comp_mapping.get('methods', []))}")
    else:
        print("❌ method_mapping.json НЕ НАЙДЕН")

    # 4. Проверяем app.py логику
    print("\n" + "=" * 80)
    print("📌 ШАГ 4: Проверяем, что говорит app.py")
    print("-" * 80)

    # Проверяем, есть ли в app.py правильная логика
    app_path = Path(__file__).parent.parent / "app.py"
    if app_path.exists():
        with open(app_path, 'r', encoding='utf-8') as f:
            app_content = f.read()

        # Ищем правильную логику
        if "hasattr(req, 'methods')" in app_content:
            print("✅ В app.py есть проверка hasattr(req, 'methods')")
        else:
            print("❌ В app.py НЕТ проверки hasattr(req, 'methods')")

        # Ищем, где используется method_mapping
        if "method_mapping.get" in app_content:
            print("⚠️ В app.py есть вызов method_mapping.get (используется как fallback)")
        else:
            print("❌ В app.py НЕТ вызова method_mapping.get")

        # Проверяем, что priority правильная
        lines = app_content.split('\n')
        for i, line in enumerate(lines):
            if "hasattr(req, 'methods')" in line:
                print(f"   Строка {i + 1}: {line.strip()}")
                # Проверяем, что идет перед method_mapping
                next_lines = lines[i:i + 10]
                for j, nl in enumerate(next_lines):
                    if "method_mapping" in nl:
                        print(f"   Строка {i + j + 1}: {nl.strip()}")
                        if i < i + j:
                            print(f"   ✅ hasattr идет ПЕРЕД method_mapping (правильно)")
                        else:
                            print(f"   ❌ hasattr идет ПОСЛЕ method_mapping (неправильно!)")
                        break
    else:
        print("❌ app.py НЕ НАЙДЕН")

    # 5. ИТОГ
    print("\n" + "=" * 80)
    print("📊 ИТОГОВЫЙ ДИАГНОЗ")
    print("-" * 80)

    has_methods = comp_req.methods if hasattr(comp_req, 'methods') and comp_req.methods else []
    agg_methods = comp_found.get('methods', []) if comp_found else []

    print(f"1. В req.methods: {len(has_methods)} методов")
    print(f"2. В aggregated: {len(agg_methods)} методов")

    if has_methods and not agg_methods:
        print("\n❌ ПРОБЛЕМА: В aggregator.py теряется поле 'methods'!")
        print("   Нужно исправить src/engine/aggregator.py в _format_requirement()")
    elif has_methods and agg_methods:
        print("\n✅ В aggregator.py всё нормально, поле 'methods' сохраняется")

        # Проверяем, совпадают ли методы
        has_set = set(has_methods)
        agg_set = set(agg_methods)
        if has_set == agg_set:
            print("   ✅ Методы в req и aggregated совпадают")
            print("\n❌ ПРОБЛЕМА: В app.py используется method_mapping вместо req.methods!")
            print("   Нужно исправить app.py в display_results()")
        else:
            print(f"   ❌ Методы НЕ совпадают!")
            print(f"      В req: {has_set}")
            print(f"      В agg: {agg_set}")
    elif not has_methods and not agg_methods:
        print("\n❌ ПРОБЛЕМА: composition_check вообще не имеет методов!")
        print("   Нужно проверить rules_engine.py _get_composition_methods()")

    print("\n" + "=" * 80)


if __name__ == "__main__":
    find_bug()