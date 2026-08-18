"""
Валидация входных данных для движка правил
"""

from typing import Optional, List
from loguru import logger

from src.data.models import ProductCharacteristics, ProductGroup, Layer, MaterialType


class ProductValidator:
    """Валидатор характеристик продукции"""

    @staticmethod
    def validate_product(data: dict) -> ProductCharacteristics:
        """
        Валидирует входные данные и возвращает модель ProductCharacteristics

        Args:
            data: Словарь с характеристиками продукции

        Returns:
            ProductCharacteristics: Валидированная модель

        Raises:
            ValueError: Если данные не проходят валидацию
        """
        logger.debug(f"Validating product data: {data}")

        # Проверяем обязательные поля
        if "name" not in data or not data["name"]:
            raise ValueError("Необходимо указать наименование продукции")

        # Проверяем группу
        if "group" in data and data["group"]:
            try:
                group = ProductGroup(data["group"])
            except ValueError:
                raise ValueError(f"Неверная группа продукции: {data['group']}")
        else:
            # Пытаемся определить группу автоматически
            group = None

        # Проверяем слой
        if "layer" in data and data["layer"] is not None:
            try:
                layer = Layer(data["layer"])
            except ValueError:
                raise ValueError(f"Неверный слой: {data['layer']}")
        else:
            layer = None

        # Проверяем материал
        if "material" not in data or not data["material"]:
            raise ValueError("Необходимо указать тип материала")
        try:
            material = MaterialType(data["material"])
        except ValueError:
            raise ValueError(f"Неверный тип материала: {data['material']}")

        # Проверяем тип изделия (опционально)
        product_type = data.get("product_type")
        if product_type and product_type not in ["knit", "woven", ""]:
            logger.warning(f"Unknown product_type: {product_type}, using None")
            product_type = None

        # Создаем модель
        try:
            product = ProductCharacteristics(
                name=data["name"],
                group=group,
                layer=layer,
                material=material,
                product_type=product_type if product_type else None,
                is_sport=data.get("is_sport", False),
                is_table_linen=data.get("is_table_linen", False),
                is_denim_dark=data.get("is_denim_dark", False),
                is_autumn_winter=data.get("is_autumn_winter", False),
                is_summer=data.get("is_summer", False),
                footwear_subtype=data.get("footwear_subtype")
            )
            logger.debug(f"Product validated: {product}")
            return product

        except ValueError as e:
            logger.error(f"Validation error: {e}")
            raise

    @staticmethod
    def get_all_material_types() -> List[str]:
        """Возвращает список всех типов материалов"""
        return [m.value for m in MaterialType]

    @staticmethod
    def get_all_groups() -> List[str]:
        """Возвращает список всех групп продукции"""
        return [g.value for g in ProductGroup]

    @staticmethod
    def get_all_layers() -> List[int]:
        """Возвращает список всех слоев"""
        return [l.value for l in Layer if l != Layer.NOT_APPLICABLE]