"""
Сервис для обработки продукции
"""

from typing import List, Dict, Any, Optional, Set, Tuple
from loguru import logger

from src.data.models import (
    ProductGroup, Layer, TestResult, TestRequirement,
    CertificationType, TestEnvironment, MaterialType
)
from src.engine.rules_engine import RulesEngine
from src.engine.aggregator import ResultAggregator


class ProductProcessor:
    """Обработчик продукции - основная бизнес-логика"""

    def __init__(self, engine: RulesEngine, aggregator: ResultAggregator):
        self.engine = engine
        self.aggregator = aggregator

    def process_multiple_materials(
            self,
            product_name: str,
            materials: List[str],
            group: Optional[str] = None,
            layer: Optional[int] = None,
            params: Optional[Dict[str, bool]] = None
    ) -> Dict[str, Any]:
        """
        Обрабатывает продукцию с несколькими материалами

        Returns:
            Dict с результатами:
            - result: финальный TestResult
            - aggregated: агрегированный результат
            - materials: список материалов (названия)
            - auto_detected: bool
        """
        params = params or {}
        all_requirements: List[TestRequirement] = []
        all_notes: Set[str] = set()
        all_exceptions: Set[str] = set()
        all_cert_types: Set[str] = set()
        all_environments: Set[str] = set()
        all_groups: Set[str] = set()
        all_layers: Set[int] = set()
        all_materials_names: List[str] = []

        auto_detect_group = group == "" or group is None
        auto_detect_layer = layer is None or layer == ""

        for material in materials:
            product_data = {
                "name": product_name,
                "material": material,
                **params,
                "auto_detected": auto_detect_group or auto_detect_layer
            }

            if not auto_detect_group:
                product_data["group"] = group
            if not auto_detect_layer and layer:
                product_data["layer"] = int(layer)

            try:
                result = self.engine.process(product_data)

                all_requirements.extend(result.requirements)
                all_notes.update(result.notes)
                all_exceptions.update(result.exceptions_applied)
                all_cert_types.add(result.certification_type.value)
                if result.test_environment:
                    all_environments.add(result.test_environment.value)
                all_groups.add(result.group.value)
                if result.layer:
                    all_layers.add(result.layer.value)
                all_materials_names.append(material)

                logger.debug(f"Processed material: {material}")

            except Exception as e:
                logger.error(f"Error processing material {material}: {e}")
                raise

        if not all_requirements:
            return {
                "result": None,
                "aggregated": None,
                "materials": all_materials_names,
                "auto_detected": auto_detect_group or auto_detect_layer,
                "error": "No requirements found"
            }

        # Удаляем дубликаты
        unique_requirements = {}
        for req in all_requirements:
            if req.id not in unique_requirements:
                unique_requirements[req.id] = req
        final_requirements = list(unique_requirements.values())

        final_group = list(all_groups)[0] if all_groups else "textile"
        final_layer = list(all_layers)[0] if all_layers else None
        final_cert_type = "certification" if "certification" in all_cert_types else "declaration"
        final_environment = list(all_environments)[0] if all_environments else None

        final_result = TestResult(
            product_name=product_name,
            group=ProductGroup(final_group),
            layer=Layer(final_layer) if final_layer else None,
            material=MaterialType(materials[0]) if materials else None,
            certification_type=CertificationType(final_cert_type),
            test_environment=TestEnvironment(final_environment) if final_environment else None,
            requirements=final_requirements,
            exceptions_applied=list(all_exceptions),
            notes=list(all_notes)
        )

        return {
            "result": final_result,
            "aggregated": self.aggregator.aggregate(final_result),
            "materials": all_materials_names,
            "auto_detected": auto_detect_group or auto_detect_layer,
            "error": None
        }