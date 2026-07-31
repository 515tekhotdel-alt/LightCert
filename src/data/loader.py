"""
Загрузчик данных из JSON-файлов базы знаний
"""

import json
from pathlib import Path
from typing import Dict, Any, List, Optional
from loguru import logger

from src.data.models import (
    TestRule,
    ExceptionRule,
    TestRequirement,
    ProductGroup,
    Layer,
    MaterialType,
    TestEnvironment,
    CertificationType
)


class KnowledgeBaseLoader:
    """Загрузчик базы знаний из JSON-файлов"""

    def __init__(self, base_path: Optional[Path] = None):
        """
        Инициализация загрузчика

        Args:
            base_path: Путь к папке knowledge_base
        """
        if base_path is None:
            # Определяем путь относительно текущего файла
            self.base_path = Path(__file__).parent / "knowledge_base"
        else:
            self.base_path = Path(base_path)

        self._data: Dict[str, Any] = {}
        self._loaded = False
        logger.info(f"KnowledgeBaseLoader initialized with path: {self.base_path}")

    def load_all(self) -> Dict[str, Any]:
        """Загружает все JSON-файлы из папки knowledge_base"""
        if self._loaded:
            return self._data

        files = [
            "classification.json",
            "test_rules.json",
            "test_reference.json",
            "layer_rules.json",
            "material_rules.json",
            "exceptions.json",
            "product_groups.json",
            "appendix_4_rules.json"
        ]

        for filename in files:
            file_path = self.base_path / filename
            if file_path.exists():
                try:
                    with open(file_path, 'r', encoding='utf-8') as f:
                        self._data[filename.replace('.json', '')] = json.load(f)
                    logger.debug(f"Loaded: {filename}")
                except Exception as e:
                    logger.error(f"Error loading {filename}: {e}")
            else:
                logger.warning(f"File not found: {file_path}")

        self._loaded = True
        return self._data

    def get(self, key: str, default: Any = None) -> Any:
        """Получает данные по ключу"""
        if not self._loaded:
            self.load_all()
        return self._data.get(key, default)

    def get_rules(self) -> List[TestRule]:
        """Возвращает список правил из test_rules.json"""
        data = self.get("test_rules", {})
        rules_data = data.get("rules", [])

        rules = []
        for rule_data in rules_data:
            try:
                # Парсим условие
                condition_data = rule_data.get("condition", {})
                condition = {
                    "group": ProductGroup(condition_data.get("group")) if condition_data.get("group") else None,
                    "layer": Layer(condition_data.get("layer")) if condition_data.get("layer") is not None else None,
                    "material": [MaterialType(m) for m in condition_data.get("material", [])] if condition_data.get(
                        "material") else None,
                    "type": condition_data.get("type"),
                    "design": condition_data.get("design"),
                    "fabric_type": condition_data.get("fabric_type")
                }

                # Парсим результат
                result_data = rule_data.get("result", {})
                result = {
                    "tests": result_data.get("tests", []),
                    "environment": TestEnvironment(result_data.get("environment")) if result_data.get(
                        "environment") else None,
                    "certification_type": CertificationType(result_data.get("certification_type")) if result_data.get(
                        "certification_type") else None
                }

                rules.append(TestRule(
                    id=rule_data.get("id", ""),
                    condition=condition,
                    result=result,
                    description=rule_data.get("description")
                ))
            except Exception as e:
                logger.error(f"Error parsing rule {rule_data.get('id', 'unknown')}: {e}")

        return rules

    def get_exceptions(self) -> List[ExceptionRule]:
        """Возвращает список исключений из exceptions.json"""
        data = self.get("exceptions", {})
        exceptions_data = data.get("exceptions", [])

        exceptions = []
        for exc_data in exceptions_data:
            try:
                condition_data = exc_data.get("condition", {})
                condition = {
                    "group": ProductGroup(condition_data.get("group")) if condition_data.get("group") else None,
                    "layer": Layer(condition_data.get("layer")) if condition_data.get("layer") is not None else None,
                    "type": condition_data.get("type"),
                    "design": condition_data.get("design"),
                    "fabric_type": condition_data.get("fabric_type")
                }

                exceptions.append(ExceptionRule(
                    id=exc_data.get("id", ""),
                    condition=condition,
                    excluded_tests=exc_data.get("excluded_tests", []),
                    adjustments=exc_data.get("adjustments"),
                    reason=exc_data.get("reason", ""),
                    note=exc_data.get("note")
                ))
            except Exception as e:
                logger.error(f"Error parsing exception {exc_data.get('id', 'unknown')}: {e}")

        return exceptions

    def get_test_reference(self) -> Dict[str, Dict]:
        """Возвращает справочник показателей"""
        data = self.get("test_reference", {})
        return data.get("tests", {})

    def get_layer_rules(self) -> Dict[str, Any]:
        """Возвращает правила по слоям"""
        data = self.get("layer_rules", {})
        return data.get("rules", {})

    def get_material_rules(self) -> Dict[str, Any]:
        """Возвращает правила по материалам"""
        data = self.get("material_rules", {})
        return data.get("materials", {})

    def get_classification(self) -> Dict[str, Any]:
        """Возвращает классификаторы"""
        data = self.get("classification", {})
        return data

    def get_product_groups(self) -> Dict[str, Any]:
        """Возвращает маппинг продукции"""
        data = self.get("product_groups", {})
        return data.get("mapping", {})