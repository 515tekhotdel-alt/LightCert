"""
Тесты для загрузчика данных
"""

import pytest
from pathlib import Path
from src.data.loader import KnowledgeBaseLoader


class TestKnowledgeBaseLoader:
    """Тесты для KnowledgeBaseLoader"""

    def test_loader_initialization(self):
        """Проверка инициализации загрузчика"""
        loader = KnowledgeBaseLoader()
        assert loader is not None
        assert loader.base_path.exists()
        assert not loader._loaded

    def test_load_all(self):
        """Проверка загрузки всех данных"""
        loader = KnowledgeBaseLoader()
        data = loader.load_all()

        # Проверяем, что все ключи присутствуют
        expected_keys = [
            "classification",
            "test_rules",
            "test_reference",
            "layer_rules",
            "material_rules",
            "exceptions",
            "product_groups"
        ]

        for key in expected_keys:
            assert key in data, f"Key '{key}' not found in loaded data"

    def test_get_method(self):
        """Проверка метода get"""
        loader = KnowledgeBaseLoader()

        # Проверяем получение существующего ключа
        classification = loader.get("classification")
        assert classification is not None
        assert "version" in classification

        # Проверяем получение несуществующего ключа
        missing = loader.get("non_existent_key", "default_value")
        assert missing == "default_value"

    def test_get_rules(self):
        """Проверка получения правил"""
        loader = KnowledgeBaseLoader()
        rules = loader.get_rules()

        assert isinstance(rules, list)
        if len(rules) > 0:
            rule = rules[0]
            assert rule.id is not None
            assert rule.condition is not None

    def test_get_exceptions(self):
        """Проверка получения исключений"""
        loader = KnowledgeBaseLoader()
        exceptions = loader.get_exceptions()

        assert isinstance(exceptions, list)
        if len(exceptions) > 0:
            exc = exceptions[0]
            assert exc.id is not None
            assert exc.reason is not None

    def test_get_test_reference(self):
        """Проверка получения справочника показателей"""
        loader = KnowledgeBaseLoader()
        ref = loader.get_test_reference()

        assert isinstance(ref, dict)
        # Проверяем наличие хотя бы одного показателя
        if len(ref) > 0:
            test_id = list(ref.keys())[0]
            assert "name" in ref[test_id]
            assert "unit" in ref[test_id]

    def test_get_layer_rules(self):
        """Проверка получения правил по слоям"""
        loader = KnowledgeBaseLoader()
        rules = loader.get_layer_rules()

        assert isinstance(rules, dict)
        # Проверяем наличие правил для слоев 1, 2, 3
        for layer in ["1", "2", "3", "not_applicable"]:
            assert layer in rules, f"Layer '{layer}' not found in layer rules"

    def test_get_material_rules(self):
        """Проверка получения правил по материалам"""
        loader = KnowledgeBaseLoader()
        materials = loader.get_material_rules()

        assert isinstance(materials, dict)
        # Проверяем наличие хотя бы одного материала
        assert len(materials) > 0

    def test_get_classification(self):
        """Проверка получения классификаторов"""
        loader = KnowledgeBaseLoader()
        classification = loader.get_classification()

        assert isinstance(classification, dict)
        assert "product_groups" in classification
        assert "layers" in classification
        assert "material_types" in classification

    def test_get_product_groups(self):
        """Проверка получения маппинга продукции"""
        loader = KnowledgeBaseLoader()
        mapping = loader.get_product_groups()

        assert isinstance(mapping, dict)
        assert len(mapping) > 0