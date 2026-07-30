"""
Фикстуры для pytest
"""

import pytest
from pathlib import Path
from src.data.loader import KnowledgeBaseLoader


@pytest.fixture
def loader():
    """Фикстура для загрузчика данных"""
    return KnowledgeBaseLoader()


@pytest.fixture
def sample_product():
    """Фикстура с образцом продукции"""
    return {
        "name": "Футболка хлопковая",
        "group": "textile",
        "layer": 1,
        "material": "natural",
        "is_sport": False,
        "is_table_linen": False,
        "is_denim_dark": False
    }


@pytest.fixture
def test_rules_data():
    """Фикстура с тестовыми правилами"""
    return {
        "version": "1.0.0",
        "rules": [
            {
                "id": "test_rule_001",
                "condition": {
                    "group": "textile",
                    "layer": 1
                },
                "result": {
                    "tests": ["test_1", "test_2"],
                    "environment": "water",
                    "certification_type": "certification"
                },
                "description": "Тестовое правило"
            }
        ]
    }