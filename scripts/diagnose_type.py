"""
Диагностика определения типа изделия
Проверяет, почему "Белье постельное швейное" не определяется как швейное
"""

import sys
import re
from pathlib import Path

# Добавляем путь к проекту
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.engine.category_detector import CategoryDetector
from src.engine.rules_engine import RulesEngine
from src.data.loader import KnowledgeBaseLoader


def diagnose():
    print("=" * 80)
    print("🔍 ДИАГНОСТИКА: определение типа изделия")
    print("=" * 80)

    product_name = "Белье постельное швейное для взрослых из хлопчатобумажных тканей: простыни, с товарным знаком 'Хлопковый дом'. Состав: 100% хлопок. Цвет: серый с рисунком. Размер: 150х215 см. Артикул: SH-1522"

    print(f"\n📦 Название продукта:")
    print(f"   {product_name}")

    # ============================================================
    # ШАГ 1: Проверяем get_normalized_words()
    # ============================================================
    print("\n" + "=" * 80)
    print("📌 ШАГ 1: get_normalized_words()")
    print("-" * 80)

    detector = CategoryDetector()

    if detector.morph is None:
        print("❌ pymorphy3 НЕ ЗАГРУЖЕН! Установите: pip install pymorphy3")
        return

    normalized_words = detector.get_normalized_words(product_name)

    print(f"✅ Нормализованных слов: {len(normalized_words)}")
    print(f"\n   Список слов:")
    for i, word in enumerate(normalized_words[:20], 1):
        print(f"   {i}. '{word}'")
    if len(normalized_words) > 20:
        print(f"   ... и еще {len(normalized_words) - 20} слов")

    # Проверяем наличие ключевых слов
    print(f"\n   🔍 Проверка ключевых слов:")

    knit_keywords = ["трикотаж", "вязан", "свитер", "джемпер", "пуловер", "фуфайка", "майка", "колготки", "носки",
                     "чулки", "гетры", "водолазка", "лонгслив", "топ", "ползунки", "распашонка", "кардиган", "болеро",
                     "кальсоны", "тельняшка", "борцовка"]
    woven_keywords = ["швейное", "швейный", "швейная", "швейные", "тканое", "тканый", "простыня", "наволочка",
                      "пододеяльник", "пододеяльники", "белье постельное", "скатерть", "салфетка", "полотенце", "штора",
                      "гардина", "портьера", "занавеска", "покрывало", "плед", "пальто", "плащ", "брюки", "юбка",
                      "блузка", "рубашка", "сорочка", "пиджак", "жакет", "костюм", "платье", "сарафан", "халат",
                      "фартук", "комбинезон", "полукомбинезон", "боди"]

    found_knit = []
    found_woven = []

    for word in normalized_words:
        word_lower = word.lower()
        if word_lower in knit_keywords:
            found_knit.append(word)
        if word_lower in woven_keywords:
            found_woven.append(word)

    if found_knit:
        print(f"   ✅ Найдены ТРИКОТАЖНЫЕ ключевые слова: {found_knit}")
    else:
        print(f"   ❌ Трикотажные ключевые слова НЕ НАЙДЕНЫ")

    if found_woven:
        print(f"   ✅ Найдены ШВЕЙНЫЕ ключевые слова: {found_woven}")
    else:
        print(f"   ❌ Швейные ключевые слова НЕ НАЙДЕНЫ")

    # ============================================================
    # ШАГ 2: Проверяем _determine_product_type()
    # ============================================================
    print("\n" + "=" * 80)
    print("📌 ШАГ 2: _determine_product_type()")
    print("-" * 80)

    loader = KnowledgeBaseLoader()
    engine = RulesEngine(loader)

    product_type = engine._determine_product_type(product_name)

    print(f"✅ Результат: {product_type}")

    if product_type == "woven":
        print("   ✅ ТИП ОПРЕДЕЛЕН КАК ШВЕЙНОЕ!")
    elif product_type == "knit":
        print("   ✅ ТИП ОПРЕДЕЛЕН КАК ТРИКОТАЖНОЕ!")
    else:
        print("   ❌ ТИП НЕ ОПРЕДЕЛЕН!")

    # ============================================================
    # ШАГ 3: Проверяем _get_composition_methods()
    # ============================================================
    print("\n" + "=" * 80)
    print("📌 ШАГ 3: _get_composition_methods()")
    print("-" * 80)

    from src.data.models import ProductCharacteristics, ProductGroup, Layer, MaterialType

    # Создаем тестовый продукт
    product = ProductCharacteristics(
        name=product_name,
        group=ProductGroup.TEXTILE,
        layer=Layer.FIRST,
        material=MaterialType.NATURAL,
        product_type=None  # ← пусть определяет автоматически
    )

    methods = engine._get_composition_methods(product)

    print(f"✅ Найдено методов: {len(methods)}")
    if methods:
        print(f"\n   Методы для состава сырья:")
        for i, method in enumerate(methods, 1):
            print(f"   {i}. {method}")
    else:
        print("   ❌ МЕТОДЫ НЕ НАЙДЕНЫ!")

    # ============================================================
    # ИТОГ
    # ============================================================
    print("\n" + "=" * 80)
    print("📊 ИТОГОВЫЙ ДИАГНОЗ")
    print("-" * 80)

    if found_woven:
        print("✅ В названии найдены ШВЕЙНЫЕ ключевые слова")
    else:
        print("❌ В названии НЕ найдены ШВЕЙНЫЕ ключевые слова")

    if product_type == "woven":
        print("✅ _determine_product_type() вернул 'woven'")
    else:
        print(f"❌ _determine_product_type() вернул '{product_type}'")

    if methods:
        print(f"✅ _get_composition_methods() вернул {len(methods)} методов")
    else:
        print("❌ _get_composition_methods() НЕ вернул методы")

    print("\n" + "=" * 80)


if __name__ == "__main__":
    diagnose()