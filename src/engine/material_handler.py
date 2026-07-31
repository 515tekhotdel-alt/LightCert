"""
Обработчик материалов для химических показателей
"""

from typing import Dict, Any, List, Optional
from loguru import logger

from src.data.models import MaterialType, TestEnvironment, ProductCharacteristics
from src.data.loader import KnowledgeBaseLoader


class MaterialHandler:
    """Обработчик правил для материалов"""

    def __init__(self, loader: Optional[KnowledgeBaseLoader] = None):
        """
        Инициализация обработчика материалов

        Args:
            loader: Загрузчик базы знаний (если None, создается новый)
        """
        self.loader = loader or KnowledgeBaseLoader()
        self.material_rules = self.loader.get_material_rules()
        self.test_reference = self.loader.get_test_reference()
        logger.debug(f"MaterialHandler initialized with {len(self.material_rules)} materials")

    def get_material_info(self, material: MaterialType) -> Dict[str, Any]:
        """
        Получает информацию о материале

        Args:
            material: Тип материала

        Returns:
            Dict[str, Any]: Информация о материале
        """
        material_key = material.value
        if material_key in self.material_rules:
            return self.material_rules[material_key]
        else:
            logger.warning(f"Material {material} not found in rules")
            return {}

    def get_substances(self, material: MaterialType, environment: TestEnvironment) -> List[Dict[str, Any]]:
        """
        Получает список веществ для материала с учетом среды

        Args:
            material: Тип материала
            environment: Среда испытаний (water/air)

        Returns:
            List[Dict[str, Any]]: Список веществ с нормативами
        """
        info = self.get_material_info(material)
        appendix_3 = info.get("appendix_3", {})
        substances = appendix_3.get("substances", [])

        result = []
        for substance in substances:
            norm_key = "water" if environment == TestEnvironment.WATER else "air"
            norm = substance.get(norm_key)

            # Пропускаем, если норматив не указан
            if norm is None:
                continue

            result.append({
                "name": substance.get("name"),
                "norm": norm,
                "environment": environment.value,
                "unit": "мг/дм³" if environment == TestEnvironment.WATER else "мг/м³"
            })

        return result

    def get_substances_for_all_environments(self, material: MaterialType) -> Dict[str, List[Dict[str, Any]]]:
        """
        Получает список веществ для материала для всех сред

        Args:
            material: Тип материала

        Returns:
            Dict[str, List[Dict[str, Any]]]: Словарь с ключами 'water' и 'air'
        """
        return {
            "water": self.get_substances(material, TestEnvironment.WATER),
            "air": self.get_substances(material, TestEnvironment.AIR)
        }

    def get_material_name(self, material: MaterialType) -> str:
        """
        Получает название материала

        Args:
            material: Тип материала

        Returns:
            str: Название материала
        """
        info = self.get_material_info(material)
        return info.get("name", material.value)

    def get_substance_names(self, material: MaterialType, environment: TestEnvironment) -> List[str]:
        """
        Получает список названий веществ для материала

        Args:
            material: Тип материала
            environment: Среда испытаний

        Returns:
            List[str]: Список названий веществ
        """
        substances = self.get_substances(material, environment)
        return [s["name"] for s in substances]

    def has_substances(self, material: MaterialType, environment: TestEnvironment) -> bool:
        """
        Проверяет, есть ли вещества для материала в данной среде

        Args:
            material: Тип материала
            environment: Среда испытаний

        Returns:
            bool: True если есть вещества
        """
        return len(self.get_substances(material, environment)) > 0