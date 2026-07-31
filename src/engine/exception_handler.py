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

        for exception in self.exceptions:
            if self._is_exception_applicable(exception, product):
                applicable.append(exception)
                logger.debug(f"Exception {exception.id} applicable: {exception.reason}")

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

        # Проверяем тип
        if condition.type is not None:
            if condition.type == "sport" and not product.is_sport:
                return False
            if condition.type == "table_linen" and not product.is_table_linen:
                return False
            if condition.type == "dining_and_kitchen_linen" and not product.is_table_linen:
                return False
            if condition.type == "overalls_and_trousers_autumn_winter" and not product.is_autumn_winter:
                return False
            if condition.type == "hosiery" and product.group != "textile":
                return False
            if condition.type == "corsetry" and product.group != "textile":
                return False
            if condition.type == "blankets_and_pillows" and product.group != "textile":
                return False
            if condition.type == "table_and_kitchen_linen" and not product.is_table_linen:
                return False

        # Проверяем дизайн
        if condition.design is not None:
            if condition.design == "high_air_permeability":
                # Для упрощения считаем, что это применимо только для определенных типов
                # В реальной системе нужна более сложная логика
                pass
            if condition.design == "air_exchange_elements":
                pass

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