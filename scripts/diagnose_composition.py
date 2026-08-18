"""
Диагностика: проверяем, какие методы генерируются для composition_check
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.engine.rules_engine import RulesEngine
from src.data.loader import KnowledgeBaseLoader


def diagnose():
    print("=" * 70)
    print("🔍 ДИАГНОСТИКА: composition_check")
    print("=" * 70)

    # Инициализация
    loader = KnowledgeBaseLoader()
    engine = RulesEngine(loader)

    # Тестовый продукт
    product_data = {
        "name": "Свитер шерстяной",
        "material": "natural",
        "group": "textile",
        "layer": 1,
        "product_type": None,  # пусть автоопределяет
        "auto_detected": False
    }

    print("\n📦 Входные данные:")
    print(f"   Название: {product_data['name']}")
    print(f"   Материал: {product_data['material']}")
    print(f"   product_type: {product_data['product_type']}")

    # Обработка
    print("\n⚙️ Обработка...")
    result = engine.process(product_data)

    # Ищем composition_check
    comp_req = None
    for req in result.requirements:
        if req.id == "composition_check":
            comp_req = req
            break

    if comp_req:
        print("\n📋 Найден composition_check:")
        print(f"   ID: {comp_req.id}")
        print(f"   Name: {comp_req.name}")
        print(f"   Methods: {comp_req.methods}")
        print(f"   Количество методов: {len(comp_req.methods)}")
        print("\n   Методы по отдельности:")
        for i, method in enumerate(comp_req.methods, 1):
            print(f"   {i}. {method}")
    else:
        print("\n❌ composition_check НЕ НАЙДЕН в требованиях!")

    # Проверяем, что в result.requirements есть composition_check
    print("\n📋 Все требования в result:")
    for req in result.requirements:
        print(f"   - {req.id}: {req.name[:30]}... (methods={len(req.methods) if hasattr(req, 'methods') else 'NONE'})")

    print("\n" + "=" * 70)


if __name__ == "__main__":
    diagnose()