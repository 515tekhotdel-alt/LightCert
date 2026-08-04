"""
Модуль для определения категории продукции с использованием морфологического анализа (pymorphy3)
"""

import re
from typing import Optional, Tuple, List
from loguru import logger

from src.data.models import ProductGroup, Layer

# Импорт pymorphy3
try:
    import pymorphy3

    MORPH_AVAILABLE = True
except ImportError:
    MORPH_AVAILABLE = False
    logger.warning("pymorphy3 not available. Install: pip install pymorphy3")


class CategoryDetector:
    """Детектор категории продукции с морфологическим анализом"""

    def __init__(self):
        """Инициализация детектора"""
        self.morph = None
        self.category_rules = {}

        if MORPH_AVAILABLE:
            try:
                self.morph = pymorphy3.MorphAnalyzer()
                self._init_category_rules()
                logger.info("CategoryDetector initialized with pymorphy3")
            except Exception as e:
                logger.error(f"Error initializing pymorphy3: {e}")
                self.morph = None
                self.category_rules = {}
        else:
            self.category_rules = {}
            logger.error("pymorphy3 not installed. Please install: pip install pymorphy3")

    def _init_category_rules(self):
        """Инициализация правил категорий с ключевыми словами"""
        self.category_rules = {
            "верхняя_одежда": {
                "group": ProductGroup.TEXTILE,
                "layer": Layer.THIRD,
                "keywords": ["пальто", "куртка", "плащ", "пуховик", "парка", "анорак", "ветровка", "накидка", "пончо",
                             "дубленка", "тулуп", "полушубок", "шуба", "манто", "бушлат", "пелерина"]
            },
            "костюмы": {
                "group": ProductGroup.TEXTILE,
                "layer": Layer.THIRD,
                "keywords": ["костюм", "пиджак", "жакет", "жилет", "блейзер", "фрак", "смокинг", "китель", "мундир"]
            },
            "шорты_брюки": {
                "group": ProductGroup.TEXTILE,
                "layer": Layer.SECOND,
                "keywords": ["шорты", "бермуды", "капри", "бриджи", "гольф", "брюки", "штаны", "джинсы", "чиносы",
                             "слаксы", "леггинсы", "лосины", "рейтузы"]
            },
            "легкое_платье": {
                "group": ProductGroup.TEXTILE,
                "layer": Layer.SECOND,
                "keywords": ["платье", "сарафан", "блузка", "блуза", "туника", "халат", "свитер", "джемпер", "пуловер",
                             "водолазка", "топ", "майка", "футболка", "поло", "лонгслив"]
            },
            "белье_нательное": {
                "group": ProductGroup.TEXTILE,
                "layer": Layer.FIRST,
                "keywords": ["трусы", "кальсоны", "подштанники", "боксеры", "сорочка", "ночнушка", "пижама",
                             "комбинация", "панталоны", "грация", "пеньюар", "фуфайка", "тельняшка", "боди", "стринги"]
            },
            "белье_постельное": {
                "group": ProductGroup.TEXTILE,
                "layer": Layer.FIRST,
                "keywords": ["простыня", "наволочка", "пододеяльник", "одеяло", "подушка"]
            },
            "белье_столовое": {
                "group": ProductGroup.TEXTILE,
                "layer": Layer.FIRST,
                "keywords": ["скатерть", "салфетка", "полотенце", "прихватка", "фартук", "передник"]
            },
            "корсетные": {
                "group": ProductGroup.TEXTILE,
                "layer": Layer.FIRST,
                "keywords": ["бюстгальтер", "лифчик", "корсет", "пояс", "коррекция", "утягивающее"]
            },
            "купальные": {
                "group": ProductGroup.TEXTILE,
                "layer": Layer.FIRST,
                "keywords": ["купальник", "плавки", "бикини", "слип", "бордшорты", "пляжный"]
            },
            "головные_уборы": {
                "group": ProductGroup.TEXTILE,
                "layer": Layer.SECOND,
                "keywords": ["шапка", "шляпа", "кепи", "фуражка", "панама", "берет", "тюбетейка", "ушанка", "капор",
                             "капюшон", "бандана", "косынка", "платок", "шарф", "палантин", "шаль"]
            },
            "чулочно_носочные": {
                "group": ProductGroup.TEXTILE,
                "layer": Layer.FIRST,
                "keywords": ["носки", "чулки", "колготки", "гольфы", "гетры", "следки", "подследники"]
            },
            "перчаточные": {
                "group": ProductGroup.TEXTILE,
                "layer": Layer.SECOND,
                "keywords": ["перчатки", "варежки", "рукавицы", "митенки", "краги"]
            },
            "обувь": {
                "group": ProductGroup.FOOTWEAR,
                "layer": None,
                "keywords": ["ботинки", "туфли", "сапоги", "кроссовки", "кеды", "шлепанцы", "босоножки", "сандалии",
                             "мокасины", "валенки", "галоши"]
            },
            "кожгалантерея": {
                "group": ProductGroup.FOOTWEAR,
                "layer": None,
                "keywords": ["сумка", "рюкзак", "портфель", "чемодан", "кошелек", "портмоне", "саквояж"]
            },
            "кожа_мех": {
                "group": ProductGroup.LEATHER_FUR,
                "layer": None,
                "keywords": ["кожа", "мех", "шуба", "дубленка", "полушубок"]
            },
            "ковры": {
                "group": ProductGroup.CARPETS,
                "layer": None,
                "keywords": ["ковер", "коврик", "дорожка", "войлок", "фетр"]
            }
        }

    def get_normalized_words(self, text: str) -> List[str]:
        """
        Получает нормализованные слова из текста с помощью pymorphy3

        Args:
            text: Исходный текст

        Returns:
            List[str]: Список нормализованных слов
        """
        if not text or self.morph is None:
            return []

        # Очистка текста
        text = re.sub(r'[^а-яА-Яa-zA-Z\s-]', '', text.lower())
        words = text.split()

        normalized = []
        for word in words:
            if len(word) < 2:
                continue
            try:
                # Получаем нормальную форму (лемму)
                parsed = self.morph.parse(word)[0]
                normalized.append(parsed.normal_form)
                # Добавляем также исходное слово
                normalized.append(word)
            except Exception as e:
                logger.debug(f"Error parsing '{word}': {e}")
                normalized.append(word)

        return list(set(normalized))

    def detect_category(self, product_name: str) -> Optional[Tuple[str, ProductGroup, Optional[Layer]]]:
        """
        Определяет категорию продукции на основе морфологического анализа

        Args:
            product_name: Название продукции

        Returns:
            Tuple: (ключ_категории, группа, слой) или None
        """
        if not product_name or self.morph is None:
            return None

        normalized_words = self.get_normalized_words(product_name)
        logger.debug(f"Normalized words for '{product_name}': {normalized_words}")

        best_match = None
        best_score = 0
        best_category = None

        for category_key, category_data in self.category_rules.items():
            keywords = category_data.get("keywords", [])
            score = 0

            for word in normalized_words:
                for keyword in keywords:
                    # Проверяем вхождение
                    if word in keyword or keyword in word:
                        # Чем длиннее совпадение, тем выше балл
                        match_len = min(len(word), len(keyword))
                        score += match_len / max(len(word), len(keyword))

            if score > best_score:
                best_score = score
                best_category = category_key

        if best_score < 0.5:
            logger.warning(f"Low confidence for '{product_name}': {best_score}")
            return None

        if best_category:
            data = self.category_rules[best_category]
            logger.info(f"Detected '{product_name}' -> {best_category} (score: {best_score:.2f})")
            return (best_category, data["group"], data["layer"])

        return None

    def get_all_keywords(self) -> List[str]:
        """Возвращает список всех ключевых слов для автоподсказок"""
        all_keywords = []
        for category_data in self.category_rules.values():
            all_keywords.extend(category_data.get("keywords", []))
        return sorted(set(all_keywords))