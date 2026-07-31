"""
Модуль для определения категории продукции по названию
"""

import json
import re
from pathlib import Path
from typing import Dict, Any, Optional, Tuple, List
from loguru import logger

from src.data.models import ProductGroup, Layer


class ProductMatcher:
    """Класс для сопоставления названия продукции с категорией ТР ТС"""
    
    def __init__(self, mapping_path: Optional[Path] = None):
        """
        Инициализация матчера
        
        Args:
            mapping_path: Путь к файлу product_mapping.json
        """
        if mapping_path is None:
            self.mapping_path = Path(__file__).parent.parent / "data" / "knowledge_base" / "product_mapping.json"
        else:
            self.mapping_path = Path(mapping_path)
        
        self.mapping = self._load_mapping()
        self.category_names = {k: v for k, v in self.mapping.get("mapping", {}).items()}
        logger.info(f"ProductMatcher initialized with {len(self.category_names)} categories")
    
    def _load_mapping(self) -> Dict[str, Any]:
        """Загружает маппинг из JSON-файла"""
        try:
            with open(self.mapping_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception as e:
            logger.error(f"Error loading product mapping: {e}")
            return {"mapping": {}}
    
    def normalize_text(self, text: str) -> str:
        """
        Нормализует текст для поиска
        
        Args:
            text: Исходный текст
            
        Returns:
            str: Нормализованный текст
        """
        if not text:
            return ""
        
        # Приводим к нижнему регистру
        text = text.lower()
        
        # Удаляем окончания (окончания, суффиксы)
        endings = [
            "ая", "ое", "ые", "ой", "ый", "ий", "их", 
            "ов", "ев", "ин", "ын", "ск", "цк",
            "ные", "ного", "ному", "ным", "ном",
            "ская", "ское", "ские", "ской", "ский",
            "ая", "яя", "ее", "ие", "ыми", "ими"
        ]
        
        for ending in endings:
            if text.endswith(ending):
                text = text[:-len(ending)]
                break
        
        # Удаляем множественное число
        if text.endswith("и") and len(text) > 3:
            text = text[:-1]
        elif text.endswith("ы") and len(text) > 3:
            text = text[:-1]
        
        # Удаляем лишние пробелы
        text = " ".join(text.split())
        
        return text.strip()
    
    def extract_keywords(self, text: str) -> List[str]:
        """
        Извлекает ключевые слова из названия
        
        Args:
            text: Исходный текст
            
        Returns:
            List[str]: Список ключевых слов
        """
        # Нормализуем текст
        text = self.normalize_text(text)
        
        # Разбиваем на слова
        words = text.split()
        
        # Удаляем стоп-слова
        stop_words = {
            "из", "для", "с", "на", "по", "от", "до", "за", "под", "над",
            "одежда", "изделие", "продукция", "товар", "вещь", "предмет",
            "мужской", "женский", "детский", "взрослый", "летний", "зимний",
            "демисезонный", "спортивный", "повседневный", "нарядный"
        }
        
        keywords = []
        for word in words:
            if word not in stop_words and len(word) > 2:
                keywords.append(word)
        
        # Добавляем составные слова (биграммы)
        for i in range(len(words) - 1):
            bigram = f"{words[i]} {words[i+1]}"
            if len(bigram) > 3:
                keywords.append(bigram)
        
        return keywords
    
    def match_category(self, product_name: str) -> Optional[Tuple[str, ProductGroup, Optional[Layer]]]:
        """
        Сопоставляет название продукции с категорией
        
        Args:
            product_name: Название продукции
            
        Returns:
            Optional[Tuple[str, ProductGroup, Optional[Layer]]]: 
                (ключ_категории, группа, слой) или None если не найдено
        """
        if not product_name:
            return None
        
        # Нормализуем название
        normalized_name = self.normalize_text(product_name)
        logger.debug(f"Normalized name: {normalized_name}")
        
        # Извлекаем ключевые слова
        keywords = self.extract_keywords(product_name)
        logger.debug(f"Keywords: {keywords}")
        
        # Ищем по ключевым словам в категориях
        best_match = None
        best_score = 0
        best_category = None
        
        for category_key, category_data in self.category_names.items():
            category_keywords = category_data.get("keywords", [])
            score = 0
            
            # Проверяем каждое ключевое слово из названия
            for keyword in keywords:
                for cat_kw in category_keywords:
                    if keyword in cat_kw or cat_kw in keyword:
                        # Чем длиннее совпадение, тем выше балл
                        match_len = min(len(keyword), len(cat_kw))
                        score += match_len / max(len(keyword), len(cat_kw))
            
            # Бонус за точное совпадение всего названия
            if normalized_name in category_keywords:
                score += 10
            
            # Бонус за вхождение всего названия в ключевое слово
            for cat_kw in category_keywords:
                if normalized_name in cat_kw:
                    score += 5
                    break
            
            if score > best_score:
                best_score = score
                best_category = category_key
                best_match = category_data
        
        # Порог совпадения
        if best_score < 0.5 and best_score > 0:
            logger.debug(f"Low score for {product_name}: {best_score}")
            # Пробуем более простой поиск
            best_category = self._simple_match(normalized_name, keywords)
        
        if best_category:
            category_data = self.category_names.get(best_category, {})
            group_str = category_data.get("group")
            layer_val = category_data.get("layer")
            
            try:
                group = ProductGroup(group_str) if group_str else None
                layer = Layer(layer_val) if layer_val is not None else None
                logger.info(f"Matched '{product_name}' -> category '{best_category}' (score: {best_score})")
                return (best_category, group, layer)
            except ValueError as e:
                logger.error(f"Invalid group/layer value: {e}")
                return None
        
        logger.warning(f"No match found for '{product_name}'")
        return None
    
    def _simple_match(self, normalized_name: str, keywords: List[str]) -> Optional[str]:
        """
        Простой поиск по ключевым словам без весов
        
        Args:
            normalized_name: Нормализованное название
            keywords: Список ключевых слов
            
        Returns:
            Optional[str]: Ключ категории или None
        """
        for category_key, category_data in self.category_names.items():
            category_keywords = category_data.get("keywords", [])
            
            # Проверяем каждое ключевое слово
            for keyword in keywords:
                for cat_kw in category_keywords:
                    if keyword in cat_kw or cat_kw in keyword:
                        return category_key
            
            # Проверяем полное название
            for cat_kw in category_keywords:
                if normalized_name in cat_kw or cat_kw in normalized_name:
                    return category_key
        
        return None
    
    def get_category_info(self, category_key: str) -> Optional[Dict[str, Any]]:
        """
        Получает информацию о категории по ключу
        
        Args:
            category_key: Ключ категории
            
        Returns:
            Optional[Dict[str, Any]]: Данные категории или None
        """
        return self.category_names.get(category_key)
    
    def get_all_categories(self) -> List[str]:
        """
        Получает список всех категорий
        
        Returns:
            List[str]: Список ключей категорий
        """
        return list(self.category_names.keys())
    
    def suggest_categories(self, product_name: str, limit: int = 3) -> List[Tuple[str, float]]:
        """
        Предлагает наиболее подходящие категории для названия
        
        Args:
            product_name: Название продукции
            limit: Максимальное количество предложений
            
        Returns:
            List[Tuple[str, float]]: Список (ключ_категории, оценка)
        """
        if not product_name:
            return []
        
        keywords = self.extract_keywords(product_name)
        suggestions = []
        
        for category_key, category_data in self.category_names.items():
            category_keywords = category_data.get("keywords", [])
            score = 0
            
            for keyword in keywords:
                for cat_kw in category_keywords:
                    if keyword in cat_kw or cat_kw in keyword:
                        match_len = min(len(keyword), len(cat_kw))
                        score += match_len / max(len(keyword), len(cat_kw))
            
            if score > 0.3:
                suggestions.append((category_key, score))
        
        # Сортируем по убыванию оценки
        suggestions.sort(key=lambda x: x[1], reverse=True)
        return suggestions[:limit]
    
    def get_all_keywords(self) -> List[str]:
        """
        Возвращает список всех ключевых слов из маппинга для автоподсказок
        
        Returns:
            List[str]: Список всех ключевых слов
        """
        all_keywords = []
        for category_key, category_data in self.category_names.items():
            keywords = category_data.get("keywords", [])
            all_keywords.extend(keywords)
        
        # Сортируем и удаляем дубликаты
        all_keywords = sorted(set(all_keywords))
        logger.debug(f"Loaded {len(all_keywords)} keywords for autocomplete")
        return all_keywords
    
    def get_category_by_keyword(self, keyword: str) -> Optional[str]:
        """
        Находит категорию по ключевому слову
        
        Args:
            keyword: Ключевое слово
            
        Returns:
            Optional[str]: Ключ категории или None
        """
        keyword_lower = keyword.lower().strip()
        for category_key, category_data in self.category_names.items():
            category_keywords = [kw.lower() for kw in category_data.get("keywords", [])]
            if keyword_lower in category_keywords:
                return category_key
        return None