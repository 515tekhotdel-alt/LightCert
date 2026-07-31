"""
Скрипт для проверки работы движка правил
"""

import sys
import json
from pathlib import Path
from pprint import pprint

# Добавляем путь к проекту
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.engine.rules_engine import RulesEngine
from src.engine.aggregator import ResultAggregator
from loguru import logger


def test_engine():
    """Тестирует движок правил"""

    logger.info("=" * 60)
    logger.info("ТЕСТ ДВИЖКА ПРАВИЛ")
    logger.info("=" * 60)

    # Создаем движок и агрегатор
    engine = RulesEngine()
    aggregator = ResultAggregator()

    # Тестовые примеры продукции
    test_products = [
        {
            "name": "Футболка хлопковая",
            "group": "textile",
            "layer": 1,
            "material": "natural",
            "is_sport": False,
            "is_table_linen": False
        },
        {
            "name": "Пальто зимнее",
            "group": "textile",
            "layer": 3,
            "material": "polyester",
            "is_autumn_winter": True
        },
        {
            "name": "Кроссовки для бега",
            "group": "footwear",
            "material": "polyurethane",
            "footwear_subtype": "sport"
        },
        {
            "name": "Кожаная сумка",
            "group": "footwear",
            "material": "leather_fur"
        },
        {
            "name": "Меховая шуба",
            "group": "leather_fur",
            "material": "leather_fur"
        }
    ]

    # Обрабатываем каждый пример
    for product_data in test_products:
        logger.info("-" * 40)
        logger.info(f"Продукция: {product_data['name']}")
        logger.info("-" * 40)

        try:
            # Обрабатываем
            result = engine.process(product_data)

            # Агрегируем
            aggregated = aggregator.aggregate(result)

            # Выводим основную информацию
            logger.info(f"Группа: {result.group.value}")
            if result.layer:
                logger.info(f"Слой: {result.layer.value}")
            logger.info(f"Материал: {result.material.value}")
            logger.info(f"Форма оценки: {result.certification_type.value}")
            if result.test_environment:
                env_name = "водная" if result.test_environment.value == "water" else "воздушная"
                logger.info(f"Среда испытаний: {env_name}")

            # Количество требований
            total = len(result.requirements)
            logger.info(f"Всего требований: {total}")

            # Группировка по категориям
            summary = aggregated["summary"]
            logger.info("Требования по категориям:")
            for category, count in summary["by_category"].items():
                if count > 0:
                    logger.info(f"  - {category}: {count}")

            # Выводим первые 5 требований
            if result.requirements:
                logger.info("Примеры требований:")
                for req in result.requirements[:5]:
                    env_str = f" ({req.environment.value})" if req.environment else ""
                    logger.info(f"  - {req.name}{env_str}")

            # Выводим примечания
            if result.notes:
                logger.info("Примечания:")
                for note in result.notes:
                    logger.info(f"  - {note}")

            # Выводим исключения
            if result.exceptions_applied:
                logger.info("Применены исключения:")
                for exc in result.exceptions_applied:
                    logger.info(f"  - {exc}")

            # Сохраняем полный результат в JSON
            output_file = Path(
                __file__).parent.parent / "data" / "samples" / f"result_{product_data['name'].replace(' ', '_')}.json"
            output_file.parent.mkdir(parents=True, exist_ok=True)

            with open(output_file, 'w', encoding='utf-8') as f:
                json.dump(aggregated, f, ensure_ascii=False, indent=2, default=str)
            logger.info(f"Результат сохранен в: {output_file}")

            # Выводим Markdown (если есть требования)
            if result.requirements:
                md = aggregator.to_markdown(result)
                md_file = output_file.with_suffix('.md')
                with open(md_file, 'w', encoding='utf-8') as f:
                    f.write(md)
                logger.info(f"Markdown сохранен в: {md_file}")

        except Exception as e:
            logger.error(f"Ошибка при обработке {product_data['name']}: {e}")
            import traceback
            traceback.print_exc()

        logger.info("")

    logger.info("=" * 60)
    logger.info("✅ ТЕСТ ЗАВЕРШЕН")
    logger.info("=" * 60)


if __name__ == "__main__":
    test_engine()