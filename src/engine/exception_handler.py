"""
Обработчик исключений из общих правил
"""

from typing import List, Dict, Any, Optional, Set
from loguru import logger

from src.data.models import ProductCharacteristics, ExceptionRule
from src.data.loader import KnowledgeBaseLoader


class ExceptionHandler:
    """Обработчик исключений"""

    def __init__(self, loader: Optional[KnowledgeBaseLoader] = None):
        """
        Инициализация обработчика исключений

        Args:
            loader: Загрузчик базы знаний (если None, создается новый)
        """
        self.loader = loader or KnowledgeBaseLoader()
        self.exceptions = self.loader.get_exceptions()
        self.test_reference = self.loader.get_test_reference()
        logger.debug(f"ExceptionHandler initialized with {len(self.exceptions)} exceptions")

    def find_applicable_exceptions(self, product: ProductCharacteristics) -> List[ExceptionRule]:
        """
        Находит все исключения, применимые к продукции

        Args:
            product: Характеристики продукции

        Returns:
            List[ExceptionRule]: Список применимых исключений
        """
        applicable = []
        logger.info(f"Checking exceptions for product: '{product.name}'")

        for exception in self.exceptions:
            is_applicable = self._is_exception_applicable(exception, product)
            logger.info(f"  Exception {exception.id}: applicable={is_applicable}, condition_type={exception.condition.type}")
            if is_applicable:
                applicable.append(exception)
                logger.debug(f"Exception {exception.id} applicable: {exception.reason}")

        logger.info(f"Total applicable exceptions: {len(applicable)}")
        return applicable

    def _is_exception_applicable(self, exception: ExceptionRule, product: ProductCharacteristics) -> bool:
        """
        Проверяет, применимо ли исключение к продукции

        Args:
            exception: Исключение
            product: Характеристики продукции

        Returns:
            bool: True если применимо
        """
        condition = exception.condition

        # Проверяем группу
        if condition.group is not None and condition.group != product.group:
            return False

        # Проверяем слой
        if condition.layer is not None and condition.layer != product.layer:
            return False

        # Проверяем тип - только если в условии есть конкретный тип
        if condition.type is not None:
            # Проверяем каждый тип отдельно
            if condition.type == "sport":
                if product.is_sport:
                    logger.info(f"    Sport exception: matched! is_sport={product.is_sport}")
                    return True
                logger.info(f"    Sport exception: not matched, is_sport={product.is_sport}")
                return False

            if condition.type == "table_linen" and not product.is_table_linen:
                return False
            if condition.type == "dining_and_kitchen_linen" and not product.is_table_linen:
                return False
            if condition.type == "overalls_and_trousers_autumn_winter" and not product.is_autumn_winter:
                return False
            if condition.type == "hosiery":
                # Для чулочно-носочных изделий проверяем по ключевым словам в названии
                hosiery_keywords = ["носки", "чулки", "колготки", "гольфы", "гетры", "следки", "носочки", "подследники"]
                product_name_lower = product.name.lower()
                for kw in hosiery_keywords:
                    if kw in product_name_lower:
                        logger.info(f"    Matched hosiery keyword: '{kw}' in '{product_name_lower}'")
                        return True
                logger.info(f"    No hosiery keyword found in '{product_name_lower}'")
                return False
            if condition.type == "corsetry":
                corsetry_keywords = ["корсет", "бюстгальтер", "лифчик", "пояс", "утягивающий"]
                if any(kw in product.name.lower() for kw in corsetry_keywords):
                    return True
                return False
            if condition.type == "swimwear":
                swimwear_keywords = ["купальник", "плавки", "бикини", "слип", "бордшорты", "пляжный"]
                if any(kw in product.name.lower() for kw in swimwear_keywords):
                    return True
                return False
            if condition.type == "blankets_and_pillows":
                blankets_keywords = ["одеяло", "подушка", "плед", "покрывало"]
                if not any(kw in product.name.lower() for kw in blankets_keywords):
                    return False
            if condition.type == "table_and_kitchen_linen" and not product.is_table_linen:
                return False
            # Если тип в условии, но не совпал ни с одним из выше, возвращаем False
            return False

        # Проверяем дизайн - только если в условии есть дизайн
        if condition.design is not None:
            # Для "высокой воздухопроницаемости" проверяем по названию
            if condition.design == "high_air_permeability":
                high_air_keywords = ["сарафан", "юбка", "жилет", "ажур", "сетка", "кружево", "гипюр"]
                if not any(kw in product.name.lower() for kw in high_air_keywords):
                    return False
            if condition.design == "air_exchange_elements":
                # Конструктивные элементы - сложно определить без доп. данных
                # Пропускаем это исключение, так как оно слишком общее
                return False

        # Проверяем тип ткани
        if condition.fabric_type is not None:
            if condition.fabric_type == "denim_dark" and not product.is_denim_dark:
                return False

        return True

    def get_excluded_tests(self, product: ProductCharacteristics) -> Set[str]:
        """
        Получает список исключенных тестов для продукции

        Args:
            product: Характеристики продукции

        Returns:
            Set[str]: Множество ID исключенных тестов
        """
        applicable = self.find_applicable_exceptions(product)
        excluded = set()

        for exception in applicable:
            excluded.update(exception.excluded_tests)

        return excluded

    def get_adjustments(self, product: ProductCharacteristics) -> Dict[str, int]:
        """
        Получает корректировки для тестов

        Args:
            product: Характеристики продукции

        Returns:
            Dict[str, int]: Словарь {test_id: adjustment_value}
        """
        applicable = self.find_applicable_exceptions(product)
        adjustments = {}

        for exception in applicable:
            if exception.adjustments:
                adjustments.update(exception.adjustments)

        return adjustments

    def get_applied_exceptions_info(self, product: ProductCharacteristics) -> List[Dict[str, str]]:
        """
        Получает информацию о примененных исключениях

        Args:
            product: Характеристики продукции

        Returns:
            List[Dict[str, str]]: Список с информацией об исключениях
        """
        applicable = self.find_applicable_exceptions(product)
        return [
            {
                "id": exc.id,
                "reason": exc.reason,
                "note": exc.note or ""
            }
            for exc in applicable
        ]