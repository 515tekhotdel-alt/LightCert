"""
Скрипт для проверки работы загрузчика данных
"""

import sys
from pathlib import Path

# Добавляем путь к проекту
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.data.loader import KnowledgeBaseLoader
from src.data.models import ProductGroup, Layer, MaterialType
from loguru import logger


def test_loader():
    """Тестирует загрузчик данных"""

    logger.info("=" * 60)
    logger.info("ТЕСТ ЗАГРУЗЧИКА ДАННЫХ")
    logger.info("=" * 60)

    # Создаем загрузчик
    loader = KnowledgeBaseLoader()
    logger.info(f"✅ Загрузчик создан, путь: {loader.base_path}")

    # Загружаем все данные
    data = loader.load_all()
    logger.info(f"✅ Загружено {len(data)} файлов")

    # Проверяем классификацию
    classification = loader.get_classification()
    logger.info(f"✅ Классификация загружена: {len(classification)} разделов")

    # Проверяем правила
    rules = loader.get_rules()
    logger.info(f"✅ Правил загружено: {len(rules)}")
    for rule in rules[:2]:  # Показываем первые 2 правила
        logger.info(f"   - Правило {rule.id}: {rule.description}")

    # Проверяем исключения
    exceptions = loader.get_exceptions()
    logger.info(f"✅ Исключений загружено: {len(exceptions)}")
    for exc in exceptions[:2]:
        logger.info(f"   - Исключение {exc.id}: {exc.reason}")

    # Проверяем справочник показателей
    tests = loader.get_test_reference()
    logger.info(f"✅ Показателей загружено: {len(tests)}")
    test_ids = list(tests.keys())[:3]
    for test_id in test_ids:
        logger.info(f"   - {test_id}: {tests[test_id].get('name')}")

    # Проверяем правила по слоям
    layer_rules = loader.get_layer_rules()
    logger.info(f"✅ Правила по слоям: {len(layer_rules)} слоев")
    for layer in layer_rules:
        logger.info(f"   - Слой {layer}: {layer_rules[layer].get('name')}")

    # Проверяем правила по материалам
    material_rules = loader.get_material_rules()
    logger.info(f"✅ Правила по материалам: {len(material_rules)} материалов")
    material_list = list(material_rules.keys())[:3]
    for mat in material_list:
        logger.info(f"   - {mat}: {material_rules[mat].get('name')}")

    # Проверяем маппинг продукции
    product_mapping = loader.get_product_groups()
    logger.info(f"✅ Маппинг продукции: {len(product_mapping)} групп")
    for group in list(product_mapping.keys())[:3]:
        products = product_mapping[group].get('products', [])
        logger.info(f"   - {group}: {len(products)} продуктов")

    logger.info("=" * 60)
    logger.info("✅ ВСЕ ТЕСТЫ ПРОЙДЕНЫ УСПЕШНО!")
    logger.info("=" * 60)


if __name__ == "__main__":
    test_loader()