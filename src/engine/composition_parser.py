"""
Парсер состава продукции для автоматического определения материалов
"""

import re
from typing import List, Set, Dict, Any, Optional, Tuple
from loguru import logger


class CompositionParser:
    """Парсер состава изделия для определения материалов"""

    def __init__(self, keywords_path: Optional[str] = None):
        """
        Инициализация парсера

        Args:
            keywords_path: Путь к файлу material_keywords.json
        """
        import json
        from pathlib import Path

        if keywords_path is None:
            self.keywords_path = Path(__file__).parent.parent / "data" / "knowledge_base" / "material_keywords.json"
        else:
            self.keywords_path = Path(keywords_path)

        self.material_map = self._load_keywords()
        self._reverse_map = self._build_reverse_map()
        logger.info(f"CompositionParser initialized with {len(self.material_map)} material types")

    def _load_keywords(self) -> Dict[str, Dict[str, Any]]:
        """Загружает словарь ключевых слов"""
        try:
            import json
            with open(self.keywords_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
                return data.get("materials", {})
        except Exception as e:
            logger.error(f"Error loading material keywords: {e}")
            return {}

    def _build_reverse_map(self) -> Dict[str, str]:
        """Строит обратный маппинг: ключевое слово -> тип материала"""
        reverse_map = {}
        for material_type, material_data in self.material_map.items():
            for keyword in material_data.get("keywords", []):
                reverse_map[keyword.lower()] = material_type
        return reverse_map

    def extract_product_name(self, text: str) -> str:
        """
        Извлекает название продукции из текста

        Args:
            text: Полный текст (например, "Футболка женская, 80% хлопок, 15% полиэстер")

        Returns:
            str: Название продукции (например, "Футболка женская")
        """
        if not text:
            return ""

        # Проверяем, есть ли запятая перед составом
        # Паттерн: название, затем запятая и цифра с %
        pattern = r'^([^,]*?)(?:\s*[,;]\s*\d+%|$|\s+\d+%)'
        match = re.search(pattern, text)

        if match:
            product_name = match.group(1).strip()
            if product_name:
                return product_name

        # Если не нашли через запятую, ищем через "состав"
        # Паттерн: "название состав: 80% хлопок..."
        pattern = r'^([^:]*?)(?:\s*состав\s*[:;]|$)'
        match = re.search(pattern, text.lower())
        if match:
            product_name = text[:match.end()].strip()
            if product_name:
                return product_name

        # Если ничего не нашли, просто удаляем всё, что выглядит как проценты
        # Удаляем всё, что содержит % и идёт после запятой или точки с запятой
        cleaned = re.sub(r'[,;]\s*\d+%[^,;]*', '', text)
        cleaned = re.sub(r'\s+\d+%[^,;]*$', '', cleaned)

        if cleaned.strip():
            return cleaned.strip()

        return text.strip()

    def extract_composition(self, text: str) -> str:
        """
        Извлекает состав продукции из текста

        Args:
            text: Полный текст

        Returns:
            str: Состав (например, "80% хлопок, 15% полиэстер, 5% эластан")
        """
        if not text:
            return ""

        # Ищем часть с процентами
        pattern = r'(\d+%\s*[а-яА-Яa-zA-Z\s\-]+(?:\s*[,;]\s*\d+%\s*[а-яА-Яa-zA-Z\s\-]+)*)'
        match = re.search(pattern, text)

        if match:
            return match.group(1).strip()

        # Если не нашли, пробуем найти после "состав:"
        pattern = r'состав\s*[:;]\s*([^,;]+(?:[,;]\s*[^,;]+)*)'
        match = re.search(pattern, text.lower())
        if match:
            return match.group(1).strip()

        return ""

    def parse_composition(self, text: str) -> List[str]:
        """
        Парсит состав и возвращает список типов материалов

        Args:
            text: Строка с составом (например, "80% хлопок, 15% полиамид, 5% эластан")

        Returns:
            List[str]: Список уникальных типов материалов
        """
        if not text:
            return []

        text_lower = text.lower()
        found_materials = set()

        # Проверяем каждое ключевое слово
        for keyword, material_type in self._reverse_map.items():
            if keyword in text_lower:
                found_materials.add(material_type)
                logger.debug(f"Found keyword '{keyword}' -> {material_type}")

        result = list(found_materials)
        logger.info(f"Parsed composition: {text} -> {result}")
        return result

    def parse_composition_with_percentages(self, text: str) -> List[Dict[str, Any]]:
        """
        Парсит состав с процентами

        Args:
            text: Строка с составом

        Returns:
            List[Dict]: Список {material_type, keyword, percentage}
        """
        if not text:
            return []

        text_lower = text.lower()
        results = []

        # Ищем паттерны: "80% хлопок", "15% полиамид"
        pattern = r'(\d+(?:\.\d+)?)\s*%\s*([а-яА-Яa-zA-Z\s\-]+)'
        matches = re.findall(pattern, text)

        for percentage, name in matches:
            name_clean = name.strip().lower()
            # Ищем ключевое слово в названии
            for keyword, material_type in self._reverse_map.items():
                if keyword in name_clean:
                    results.append({
                        "material_type": material_type,
                        "keyword": keyword,
                        "percentage": float(percentage)
                    })
                    break

        logger.debug(f"Parsed with percentages: {results}")
        return results

    def get_material_info(self, material_type: str) -> Optional[Dict[str, Any]]:
        """Возвращает информацию о материале"""
        return self.material_map.get(material_type)

    def get_all_material_types(self) -> List[str]:
        """Возвращает список всех типов материалов"""
        return list(self.material_map.keys())

    def get_all_keywords(self) -> List[str]:
        """Возвращает список всех ключевых слов"""
        return list(self._reverse_map.keys())

    def extract_and_parse(self, text: str) -> Tuple[str, List[str]]:
        """
        Извлекает название и состав, парсит материалы
        Ищет материалы как в составе, так и во всем тексте
        """
        product_name = self.extract_product_name(text)
        composition = self.extract_composition(text)

        # Сначала пробуем найти материалы в составе
        materials = []
        if composition:
            materials = self.parse_composition(composition)

        # Если в составе не нашли — ищем во всем тексте
        if not materials:
            materials = self.parse_composition(text)

        # Если всё еще не нашли — пробуем по отдельным словам
        if not materials:
            text_lower = text.lower()
            for keyword, material_type in self._reverse_map.items():
                if keyword in text_lower:
                    materials.append(material_type)
                    break  # Нашли хотя бы один материал

        logger.info(f"Extracted: name='{product_name}', materials={materials}")
        return product_name, materials