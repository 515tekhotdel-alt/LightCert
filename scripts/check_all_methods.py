"""
Скрипт для проверки всех методов в проекте
Проверяет, что для всех показателей есть методы
"""

import sys
import json
from pathlib import Path
from typing import Dict, List, Set

# Добавляем путь к проекту
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.data.loader import KnowledgeBaseLoader
from src.engine.rules_engine import RulesEngine
from src.engine.aggregator import ResultAggregator
from src.services.export_service import ExportService


def load_method_mapping() -> Dict:
    """Загружает method_mapping.json"""
    path = Path(__file__).parent.parent / "src" / "data" / "knowledge_base" / "method_mapping.json"
    if path.exists():
        with open(path, 'r', encoding='utf-8') as f:
            data = json.load(f)
            return data.get("mapping", {})
    return {}


def check_all_methods():
    """Проверяет все методы для всех материалов"""

    print("=" * 60)
    print("🔍 ПРОВЕРКА МЕТОДОВ В ПРОЕКТЕ")
    print("=" * 60)

    # Загружаем method_mapping
    method_mapping = load_method_mapping()
    print(f"\n📄 Загружено ID в method_mapping: {len(method_mapping)}")

    # Инициализируем движок
    loader = KnowledgeBaseLoader()
    engine = RulesEngine(loader)
    aggregator = ResultAggregator()

    # Тестовые данные
    test_cases = [
        {
            "name": "Купальник модель бикини, 85% полиэстер, 15% эластан",
            "material": "polyurethane",  # эластан = полиуретан
            "group": "textile",
            "layer": 1
        },
        {
            "name": "Футболка хлопковая",
            "material": "natural",
            "group": "textile",
            "layer": 2
        },
        {
            "name": "Куртка демисезонная, полиэстер",
            "material": "polyester",
            "group": "textile",
            "layer": 3
        },
        {
            "name": "Ботинки кожаные",
            "material": "leather_fur",
            "group": "footwear",
            "layer": None
        }
    ]

    print("\n" + "=" * 60)
    print("📊 ПРОВЕРКА ПО ТЕСТОВЫМ ПРИМЕРАМ")
    print("=" * 60)

    all_ok = True
    missing_methods = {}

    for test_case in test_cases:
        print(f"\n▶️ Продукция: {test_case['name']}")
        print(f"   Материал: {test_case['material']}, Слой: {test_case.get('layer', 'N/A')}")

        try:
            # Обрабатываем
            result = engine.process(test_case)
            aggregated = aggregator.aggregate(result)

            # Собираем все требования
            requirements = []
            for category, items in aggregated.get("requirements", {}).items():
                requirements.extend(items)

            # Проверяем методы
            missing = []
            for req in requirements:
                test_id = req.get('id', '')
                if test_id:
                    method = ExportService._get_method_for_test(test_id)
                    if not method:
                        missing.append({
                            'id': test_id,
                            'name': req.get('name', ''),
                            'category': category
                        })

            print(f"   ✅ Требований: {len(requirements)}")
            print(f"   ✅ Без методов: {len(missing)}")

            if missing:
                print(f"   ❌ Показатели без методов:")
                for m in missing:
                    print(f"      - [{m['category']}] {m['name']} (ID: {m['id']})")
                all_ok = False
                missing_methods[test_case['name']] = missing
            else:
                print("   ✅ Все методы найдены!")

        except Exception as e:
            print(f"   ❌ Ошибка: {e}")
            all_ok = False

    # Проверяем все ID из test_rules
    print("\n" + "=" * 60)
    print("📋 ПРОВЕРКА ВСЕХ ID ИЗ test_rules.json")
    print("=" * 60)

    test_rules = loader.get("test_rules", {})
    rules = test_rules.get("rules", [])

    all_test_ids = set()
    for rule in rules:
        tests = rule.get("result", {}).get("tests", [])
        all_test_ids.update(tests)

    print(f"\n📄 Всего ID в test_rules: {len(all_test_ids)}")

    missing_in_mapping = []
    for test_id in sorted(all_test_ids):
        if test_id not in method_mapping:
            missing_in_mapping.append(test_id)

    if missing_in_mapping:
        print(f"❌ ID отсутствуют в method_mapping.json:")
        for test_id in missing_in_mapping:
            print(f"   - {test_id}")
        all_ok = False
    else:
        print("✅ Все ID из test_rules есть в method_mapping.json")

    # Проверяем volatile вещества
    print("\n" + "=" * 60)
    print("🧪 ПРОВЕРКА ЛЕТУЧИХ ВЕЩЕСТВ (Приложение 4)")
    print("=" * 60)

    appendix_4 = loader.get("appendix_4_rules", {})
    volatile_substances = appendix_4.get("substances", [])

    print(f"\n📄 Всего веществ в Приложении 4: {len(volatile_substances)}")

    for substance in volatile_substances:
        name = substance.get('name', '')
        # Генерируем ID как в rules_engine.py
        substance_id = f"volatile_{name.lower().replace(' ', '_').replace('(', '').replace(')', '').replace('ё', 'e')}"

        if substance_id in method_mapping:
            print(f"   ✅ {name} -> {substance_id}")
        else:
            print(f"   ❌ {name} -> {substance_id} (ОТСУТСТВУЕТ!)")
            all_ok = False

    # Итог
    print("\n" + "=" * 60)
    if all_ok:
        print("✅ ВСЕ ПРОВЕРКИ ПРОЙДЕНЫ! Все методы на месте.")
    else:
        print("❌ ЕСТЬ ПРОБЛЕМЫ! Проверьте вывод выше.")
    print("=" * 60)

    return all_ok, missing_methods


if __name__ == "__main__":
    ok, missing = check_all_methods()
    sys.exit(0 if ok else 1)