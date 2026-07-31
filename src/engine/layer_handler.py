"""
Обработчик слоев одежды
"""

from typing import Dict, Any, Optional, Tuple
from loguru import logger

from src.data.models import Layer, TestEnvironment, CertificationType, ProductCharacteristics
from src.data.loader import KnowledgeBaseLoader


class LayerHandler:
    """Обработчик правил для слоев одежды"""

    def __init__(self, loader: Optional[KnowledgeBaseLoader] = None):
        """
        Инициализация обработчика слоев

        Args:
            loader: Загрузчик базы знаний (если None, создается новый)
        """
        self.loader = loader or KnowledgeBaseLoader()
        self.layer_rules = self.loader.get_layer_rules()
        logger.debug(f"LayerHandler initialized with {len(self.layer_rules)} layer rules")

    def get_layer_info(self, layer: Layer) -> Dict[str, Any]:
        """
        Получает информацию о слое

        Args:
            layer: Слой одежды

        Returns:
            Dict[str, Any]: Информация о слое
        """
        layer_key = str(layer.value)
        if layer_key in self.layer_rules:
            return self.layer_rules[layer_key]
        else:
            logger.warning(f"Layer {layer} not found in rules, using default")
            return self.layer_rules.get("not_applicable", {})

    def get_certification_type(self, layer: Layer) -> CertificationType:
        """
        Определяет форму оценки соответствия для слоя

        Args:
            layer: Слой одежды

        Returns:
            CertificationType: Форма оценки соответствия
        """
        info = self.get_layer_info(layer)
        cert_type = info.get("certification_type", "depends_on_product")

        if cert_type == "certification":
            return CertificationType.CERTIFICATION
        elif cert_type == "declaration":
            return CertificationType.DECLARATION
        else:
            return CertificationType.DEPENDS

    def get_test_environment(self, layer: Layer) -> Optional[TestEnvironment]:
        """
        Определяет среду испытаний для слоя

        Args:
            layer: Слой одежды

        Returns:
            Optional[TestEnvironment]: Среда испытаний
        """
        info = self.get_layer_info(layer)
        env = info.get("test_environment")

        if env == "water":
            return TestEnvironment.WATER
        elif env == "air":
            return TestEnvironment.AIR
        else:
            return None

    def get_formaldehyde_norm(self, layer: Layer) -> Optional[int]:
        """
        Определяет норматив формальдегида для слоя

        Args:
            layer: Слой одежды

        Returns:
            Optional[int]: Норматив формальдегида в мкг/г
        """
        info = self.get_layer_info(layer)
        return info.get("formaldehyde_norm")

    def is_appendix_applicable(self, layer: Layer, appendix: str) -> bool:
        """
        Проверяет, применимо ли Приложение для слоя

        Args:
            layer: Слой одежды
            appendix: Номер Приложения (например, "2", "3", "4")

        Returns:
            bool: True если применимо
        """
        info = self.get_layer_info(layer)
        key = f"appendix_{appendix}_applicable"
        return info.get(key, False)

    def get_layer_name(self, layer: Layer) -> str:
        """
        Получает название слоя

        Args:
            layer: Слой одежды

        Returns:
            str: Название слоя
        """
        info = self.get_layer_info(layer)
        return info.get("name", f"Слой {layer.value}")

    def get_special_notes(self, layer: Layer) -> List[str]:
        """
        Получает особые примечания для слоя

        Args:
            layer: Слой одежды

        Returns:
            List[str]: Список примечаний
        """
        info = self.get_layer_info(layer)
        return info.get("special_notes", [])