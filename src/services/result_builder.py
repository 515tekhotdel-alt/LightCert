"""
Сервис для сборки и форматирования результатов
"""

from typing import List, Dict, Any, Set, Optional
from loguru import logger

from src.data.models import (
    TestResult, TestRequirement, ProductGroup, Layer,
    CertificationType, TestEnvironment, MaterialType
)
from src.engine.aggregator import ResultAggregator


class ResultBuilder:
    """
    Сборщик результатов из нескольких обработанных материалов

    Объединяет требования из разных материалов, удаляет дубликаты,
    определяет финальные значения группы, слоя, формы оценки и среды.
    """

    def __init__(self, aggregator: ResultAggregator):
        self.aggregator = aggregator

    def build(
            self,
            product_name: str,
            requirements: List[TestRequirement],
            groups: Set[str],
            layers: Set[int],
            cert_types: Set[str],
            environments: Set[str],
            exceptions: Set[str],
            notes: Set[str],
            materials: List[str],
            auto_detected: bool = False
    ) -> Dict[str, Any]:
        """
        Собирает финальный результат из наборов данных

        Args:
            product_name: Название продукции
            requirements: Список всех требований
            groups: Набор групп
            layers: Набор слоев
            cert_types: Набор типов сертификации
            environments: Набор сред
            exceptions: Набор исключений
            notes: Набор примечаний
            materials: Список материалов
            auto_detected: Было ли автоопределение

        Returns:
            Dict с полями: result, aggregated, materials, auto_detected
        """
        logger.debug(f"Building result for {product_name} from {len(materials)} materials")

        # Удаляем дубликаты требований по id
        unique_requirements = {}
        for req in requirements:
            if req.id not in unique_requirements:
                unique_requirements[req.id] = req
        final_requirements = list(unique_requirements.values())

        # Определяем финальные значения
        final_group = list(groups)[0] if groups else "textile"
        final_layer = list(layers)[0] if layers else None
        final_cert_type = "certification" if "certification" in cert_types else "declaration"
        final_environment = list(environments)[0] if environments else None

        # Создаем финальный результат
        final_result = TestResult(
            product_name=product_name,
            group=ProductGroup(final_group),
            layer=Layer(final_layer) if final_layer else None,
            material=MaterialType(materials[0]) if materials else None,
            certification_type=CertificationType(final_cert_type),
            test_environment=TestEnvironment(final_environment) if final_environment else None,
            requirements=final_requirements,
            exceptions_applied=list(exceptions),
            notes=list(notes)
        )

        logger.info(f"Built result: {len(final_requirements)} requirements, group={final_group}")

        return {
            "result": final_result,
            "aggregated": self.aggregator.aggregate(final_result),
            "materials": materials,
            "auto_detected": auto_detected,
            "error": None
        }

    def build_from_processor_data(
            self,
            product_name: str,
            all_requirements: List[TestRequirement],
            all_notes: Set[str],
            all_exceptions: Set[str],
            all_cert_types: Set[str],
            all_environments: Set[str],
            all_groups: Set[str],
            all_layers: Set[int],
            all_materials_names: List[str],
            auto_detected: bool
    ) -> Dict[str, Any]:
        """
        Упрощенный метод сборки из данных, полученных от ProductProcessor

        Args:
            Все параметры как в process_multiple_materials
        """
        if not all_requirements:
            return {
                "result": None,
                "aggregated": None,
                "materials": all_materials_names,
                "auto_detected": auto_detected,
                "error": "No requirements found"
            }

        return self.build(
            product_name=product_name,
            requirements=all_requirements,
            groups=all_groups,
            layers=all_layers,
            cert_types=all_cert_types,
            environments=all_environments,
            exceptions=all_exceptions,
            notes=all_notes,
            materials=all_materials_names,
            auto_detected=auto_detected
        )