"""
Агрегатор результатов для формирования итогового отчета
"""

from typing import List, Dict, Any, Optional
from loguru import logger

from src.data.models import TestResult, TestRequirement


class ResultAggregator:
    """Агрегатор результатов"""

    def __init__(self):
        """Инициализация агрегатора"""
        self._group_order = {
            "biological": 1,
            "chemical": 2,
            "mechanical": 3,
            "other": 4
        }
        logger.debug("ResultAggregator initialized")

    def aggregate(self, result: TestResult) -> Dict[str, Any]:
        """
        Агрегирует результат для отображения

        Args:
            result: Результат подбора показателей

        Returns:
            Dict[str, Any]: Агрегированный результат
        """
        return {
            "product": {
                "name": result.product_name,
                "group": result.group.value,
                "layer": result.layer.value if result.layer else None,
                "material": result.material.value
            },
            "certification": {
                "type": result.certification_type.value,
                "environment": result.test_environment.value if result.test_environment else None
            },
            "requirements": self._group_requirements(result.requirements),
            "summary": self._get_summary(result),
            "exceptions": result.exceptions_applied,
            "notes": result.notes
        }

    def _group_requirements(self, requirements: List[TestRequirement]) -> Dict[str, List[Dict]]:
        """
        Группирует требования по категориям

        Args:
            requirements: Список требований

        Returns:
            Dict[str, List[Dict]]: Сгруппированные требования
        """
        groups = {
            "biological": [],
            "chemical": [],
            "mechanical": [],
            "other": []
        }

        for req in requirements:
            if req.category == "biological":
                groups["biological"].append(self._format_requirement(req))
            elif req.category == "chemical":
                groups["chemical"].append(self._format_requirement(req))
            elif req.category == "mechanical":
                groups["mechanical"].append(self._format_requirement(req))
            else:
                groups["other"].append(self._format_requirement(req))

        # Сортируем внутри каждой группы
        for group in groups:
            groups[group] = sorted(groups[group], key=lambda x: x.get("name", ""))

        return groups

    def _format_requirement(self, req: TestRequirement) -> Dict[str, Any]:
        """
        Форматирует требование для отображения

        Args:
            req: Требование

        Returns:
            Dict[str, Any]: Отформатированное требование
        """
        formatted = {
            "id": req.id,
            "name": req.name,
            "category": req.category,
            "description": req.description or "",
            "methods": req.methods if hasattr(req, 'methods') and req.methods else []  # ← ДОБАВЛЕНО
        }

        if req.unit:
            formatted["unit"] = req.unit

        if req.appendix:
            formatted["appendix"] = f"Приложение {req.appendix}"

        if req.environment:
            env_name = "водная" if req.environment.value == "water" else "воздушная"
            formatted["environment"] = env_name

        return formatted

    def _get_summary(self, result: TestResult) -> Dict[str, Any]:
        """
        Получает сводку результатов

        Args:
            result: Результат подбора показателей

        Returns:
            Dict[str, Any]: Сводка
        """
        categories = {}
        for req in result.requirements:
            if req.category not in categories:
                categories[req.category] = 0
            categories[req.category] += 1

        total = len(result.requirements)

        return {
            "total_tests": total,
            "by_category": categories,
            "has_chemical": any(req.category == "chemical" for req in result.requirements),
            "has_biological": any(req.category == "biological" for req in result.requirements),
            "has_mechanical": any(req.category == "mechanical" for req in result.requirements)
        }

    def to_markdown(self, result: TestResult) -> str:
        """Преобразует результат в Markdown-формат"""
        lines = []

        # Заголовок
        lines.append(f"# Результаты экспертизы: {result.product_name}")
        lines.append("")

        # Основная информация
        lines.append("## Основная информация")
        lines.append(f"- **Группа продукции**: {result.group.value}")
        if result.layer:
            lines.append(f"- **Слой**: {result.layer.value}")
        lines.append(f"- **Материал**: {result.material.value}")
        lines.append(f"- **Форма оценки**: {result.certification_type.value}")
        if result.test_environment:
            env_name = "водная" if result.test_environment.value == "water" else "воздушная"
            lines.append(f"- **Среда испытаний**: {env_name}")
        lines.append("")

        # Требования
        grouped = self._group_requirements(result.requirements)

        category_names = {
            "biological": "Биологические показатели",
            "chemical": "Химические показатели",
            "mechanical": "Механические показатели",
            "other": "Прочие показатели"
        }

        for category, requirements in grouped.items():
            if requirements:
                lines.append(f"## {category_names.get(category, category)}")
                for req in requirements:
                    lines.append(f"- **{req['name']}**")
                    if req.get('unit'):
                        lines.append(f"  - Единица измерения: {req['unit']}")
                    if req.get('appendix'):
                        lines.append(f"  - Норматив: {req['appendix']}")
                    if req.get('description'):
                        lines.append(f"  - Описание: {req['description']}")
                    # Добавляем методы
                    if req.get('methods'):
                        lines.append(f"  - Методы: {'; '.join(req['methods'])}")
                lines.append("")

        # Примечания
        if result.notes:
            lines.append("## Примечания")
            for note in result.notes:
                lines.append(f"- {note}")
            lines.append("")

        return "\n".join(lines)

    def to_dataframe(self, result: TestResult):
        """Преобразует результат в pandas DataFrame"""
        try:
            import pandas as pd

            data = []
            for req in result.requirements:
                row = {
                    "ID": req.id,
                    "Название": req.name,
                    "Категория": req.category,
                    "Единица": req.unit or "",
                    "Приложение": req.appendix or "",
                    "Среда": req.environment.value if req.environment else "",
                    "Методы": "; ".join(req.methods) if hasattr(req, 'methods') and req.methods else ""
                }
                data.append(row)

            return pd.DataFrame(data)
        except ImportError:
            logger.warning("pandas not installed")
            return None