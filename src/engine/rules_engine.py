"""
Главный движок правил для подбора показателей испытаний
"""

from typing import List, Dict, Any, Optional, Set, Tuple
from loguru import logger

from src.data.models import (
    ProductCharacteristics,
    TestRequirement,
    TestResult,
    TestEnvironment,
    CertificationType,
    ProductGroup,
    Layer,
    MaterialType,
    TestNorm
)
from src.data.loader import KnowledgeBaseLoader
from src.engine.validators import ProductValidator
from src.engine.layer_handler import LayerHandler
from src.engine.material_handler import MaterialHandler
from src.engine.exception_handler import ExceptionHandler
from src.engine.product_matcher import ProductMatcher
from src.engine.category_detector import CategoryDetector


class RulesEngine:
    """Главный движок правил"""

    def __init__(self, loader: Optional[KnowledgeBaseLoader] = None):
        """
        Инициализация движка правил

        Args:
            loader: Загрузчик базы знаний (если None, создается новый)
        """
        self.loader = loader or KnowledgeBaseLoader()
        self.test_reference = self.loader.get_test_reference()
        self.layer_handler = LayerHandler(self.loader)
        self.material_handler = MaterialHandler(self.loader)
        self.exception_handler = ExceptionHandler(self.loader)
        self.validator = ProductValidator()
        self.matcher = ProductMatcher()
        self.category_detector = CategoryDetector()
        logger.info("RulesEngine initialized with ProductMatcher and CategoryDetector")

    def process(self, product_data: Dict[str, Any]) -> TestResult:
        """
        Обрабатывает входные данные и возвращает результат

        Args:
            product_data: Словарь с характеристиками продукции

        Returns:
            TestResult: Результат подбора показателей
        """
        logger.info(f"Processing product: {product_data.get('name', 'Unknown')}")

        # 1. Валидация входных данных
        product = self.validator.validate_product(product_data)
        logger.debug(f"Validated product: {product}")

        # 2. Определяем группу, если не указана
        if not product.group:
            # Сначала пробуем через морфологический анализатор
            matched = self.category_detector.detect_category(product.name)
            if matched:
                category_key, group, layer = matched
                if group:
                    product.group = group
                    logger.info(f"Auto-detected group (CategoryDetector): {group.value} from '{product.name}'")
                if layer and not product.layer:
                    product.layer = layer
                    logger.info(f"Auto-detected layer (CategoryDetector): {layer.value} from '{product.name}'")
            else:
                # Если не найдено, пробуем через старый матчер
                matched = self.matcher.match_category(product.name)
                if matched:
                    category_key, group, layer = matched
                    if group:
                        product.group = group
                        logger.info(f"Auto-detected group (ProductMatcher): {group.value} from '{product.name}'")
                    if layer and not product.layer:
                        product.layer = layer
                        logger.info(f"Auto-detected layer (ProductMatcher): {layer.value} from '{product.name}'")
                else:
                    logger.warning(f"Could not auto-detect group for '{product.name}'")

        # 3. Определяем слой (если не определен и это текстиль)
        if product.group == ProductGroup.TEXTILE and not product.layer:
            # Сначала пробуем через морфологический анализатор
            matched = self.category_detector.detect_category(product.name)
            if matched and matched[2]:
                product.layer = matched[2]
                logger.info(f"Auto-detected layer (CategoryDetector): {product.layer.value} from '{product.name}'")
            else:
                # Если не найдено, пробуем через старый матчер
                matched = self.matcher.match_category(product.name)
                if matched and matched[2]:
                    product.layer = matched[2]
                    logger.info(f"Auto-detected layer (ProductMatcher): {product.layer.value} from '{product.name}'")
                else:
                    # По умолчанию 2-й слой
                    product.layer = Layer.SECOND
                    logger.info(f"Default layer set to 2 for '{product.name}'")

        # 4. Определяем форму оценки соответствия
        if product.layer and product.layer != Layer.NOT_APPLICABLE:
            certification_type = self.layer_handler.get_certification_type(product.layer)
        else:
            certification_type = CertificationType.DEPENDS

        # 5. Определяем среду испытаний
        if product.layer and product.layer != Layer.NOT_APPLICABLE:
            environment = self.layer_handler.get_test_environment(product.layer)
        else:
            environment = self._determine_environment_for_group(product.group, product)

        # 6. Собираем требования (с разворачиванием химических показателей)
        requirements = self._build_requirements(product, product.layer, environment)

        # 7. Применяем исключения
        excluded_tests = self.exception_handler.get_excluded_tests(product)
        requirements = [r for r in requirements if r.id not in excluded_tests]

        # 8. Применяем корректировки
        adjustments = self.exception_handler.get_adjustments(product)
        for req in requirements:
            if req.id in adjustments:
                # В будущем здесь можно применить корректировки к нормативам
                pass

        # 9. Собираем информацию об исключениях
        exceptions_info = self.exception_handler.get_applied_exceptions_info(product)
        notes = [info["reason"] for info in exceptions_info]

        # 10. Добавляем примечания от слоя
        if product.layer and product.layer != Layer.NOT_APPLICABLE:
            layer_notes = self.layer_handler.get_special_notes(product.layer)
            notes.extend(layer_notes)

        # 11. Добавляем информацию об автоопределении
        if product_data.get("auto_detected", False):
            notes.append(f"Группа и слой определены автоматически по названию '{product.name}'")

        # 12. Формируем результат
        result = TestResult(
            product_name=product.name,
            group=product.group,
            layer=product.layer,
            material=product.material,
            certification_type=certification_type,
            test_environment=environment,
            requirements=requirements,
            exceptions_applied=[info["id"] for info in exceptions_info],
            notes=notes
        )

        logger.info(f"Processing complete: {len(requirements)} requirements found")
        return result

    def suggest_categories(self, product_name: str, limit: int = 3) -> List[Tuple[str, float]]:
        """
        Предлагает категории для названия продукции

        Args:
            product_name: Название продукции
            limit: Максимальное количество предложений

        Returns:
            List[Tuple[str, float]]: Список (категория, оценка)
        """
        # Сначала пробуем через морфологический анализатор
        result = self.category_detector.detect_category(product_name)
        if result:
            category_key, group, layer = result
            return [(category_key, 1.0)]

        # Если не найдено, пробуем через старый матчер
        return self.matcher.suggest_categories(product_name, limit)

    def _determine_product_type(self, product_name: str) -> Optional[str]:
        """
        Определяет тип изделия (трикотаж/швейное) по названию
        Использует pymorphy3 для нормализации слов

        Returns:
            "knit" - трикотажное
            "woven" - швейное (тканое)
            None - не удалось определить
        """
        if not product_name:
            return None

        # Получаем нормализованные слова через CategoryDetector
        normalized_words = self.category_detector.get_normalized_words(product_name)

        # Расширенные списки ключевых слов для трикотажа
        knit_keywords = [
            "трикотаж", "вязан", "свитер", "джемпер", "пуловер",
            "фуфайка", "майка", "колготки", "носки", "чулки",
            "гетры", "водолазка", "лонгслив", "топ", "ползунки", "распашонка",
            "кардиган", "болеро", "кальсоны", "тельняшка", "борцовка"
        ]

        # Список ключевых слов для швейных изделий (только гарантированно швейные)
        woven_keywords = [
            # Явные указания типа
            "швейное", "швейный", "швейная", "швейные", "тканое", "тканый",
            # Белье постельное (всегда швейное)
            "простыня", "наволочка", "пододеяльник", "пододеяльники", "белье постельное",
            # Белье столовое (всегда швейное)
            "скатерть", "салфетка", "полотенце",
            # Текстильная галантерея (всегда швейная)
            "штора", "гардина", "портьера", "занавеска", "покрывало", "плед",
            # Одежда из тканых материалов (всегда швейная)
            "пальто", "плащ", "брюки", "юбка", "блузка", "рубашка", "сорочка",
            "пиджак", "жакет", "костюм", "платье", "сарафан", "халат", "фартук",
            "комбинезон", "полукомбинезон", "боди"
        ]

        # Проверяем каждое слово
        product_lower = product_name.lower()

        # Сначала проверяем явные указания на швейное
        for word in normalized_words:
            word_lower = word.lower()
            if word_lower in woven_keywords:
                logger.info(f"Product type detected as 'woven' from word: {word}")
                return "woven"
            if word_lower in knit_keywords:
                logger.info(f"Product type detected as 'knit' from word: {word}")
                return "knit"

        # Проверяем вхождение для составных слов
        for word in normalized_words:
            word_lower = word.lower()
            for kw in woven_keywords:
                if kw in word_lower or word_lower in kw:
                    logger.info(f"Product type detected as 'woven' from partial match: {word} -> {kw}")
                    return "woven"
            for kw in knit_keywords:
                if kw in word_lower or word_lower in kw:
                    logger.info(f"Product type detected as 'knit' from partial match: {word} -> {kw}")
                    return "knit"

        # Дополнительная проверка по полному названию
        for kw in woven_keywords:
            if kw in product_lower:
                logger.info(f"Product type detected as 'woven' from full name: {product_name} -> {kw}")
                return "woven"
        for kw in knit_keywords:
            if kw in product_lower:
                logger.info(f"Product type detected as 'knit' from full name: {product_name} -> {kw}")
                return "knit"

        logger.info(f"Product type not detected for: {product_name}")
        return None

    def _get_composition_methods(self, product: ProductCharacteristics) -> List[str]:
        """
        Подбирает методы для состава сырья в зависимости от:
        - типа изделия (трикотаж/швейное)
        - состава волокон (из выбранных материалов)
        """
        methods = []
        product_name_lower = product.name.lower()

        # 1. Определяем тип изделия
        product_type = product.product_type
        if product_type is None or product_type == "":
            # Пытаемся определить автоматически
            product_type = self._determine_product_type(product.name)
            logger.info(f"Auto-detected product type for '{product.name}': {product_type}")

        # 2. Добавляем метод в зависимости от типа
        if product_type == "knit":
            methods.append("ГОСТ 30387-95 - применяем для изделий трикотажных")
        else:
            # Для швейных или если тип не определен (по умолчанию швейное)
            methods.append("ГОСТ ISO 1833-1-2011 - применяем для изделий швейных как общий ГОСТ + добавляем частный ГОСТ")

        # 3. Определяем материалы из состава
        # Получаем материалы из продукта и из парсера
        materials = []
        if product.material:
            materials.append(product.material.value)

        # Также пробуем распарсить название
        from src.engine.composition_parser import CompositionParser
        parser = CompositionParser()
        _, parsed_materials = parser.extract_and_parse(product.name)
        materials.extend(parsed_materials)

        # Удаляем дубликаты
        materials = list(set(materials))
        logger.info(f"Detected materials for composition methods: {materials}")

        # 4. Добавляем методы для найденных материалов
        material_methods = {
            "natural": "ГОСТ ISO 1833-11-2011 - применяем для изделий в составе которых есть натуральные волокна",
            "polyamide": "ГОСТ ISO 1833-7-2011 - применяем для изделий в составе которых есть полиамидные волокна",
            "polyurethane": "ГОСТ ISO 1833-20-2014 - применяем для изделий в составе которых есть полиуретановые волокна",
            "polyester": "ГОСТ ISO 1833-24-2013 - применяем для изделий в составе которых есть полиэфирные волокна",
            "viscose_acetate": "ГОСТ ISO 1833-5-2011 - применяем для изделий в составе которых есть искусственные волокна"
        }

        for mat in materials:
            if mat in material_methods:
                methods.append(material_methods[mat])

        # 5. Удаляем дубликаты методов
        methods = list(dict.fromkeys(methods))

        logger.info(f"Composition methods for '{product.name}': {methods}")
        return methods

    def _build_requirements(
        self,
        product: ProductCharacteristics,
        layer: Optional[Layer],
        environment: Optional[TestEnvironment]
    ) -> List[TestRequirement]:
        """
        Собирает требования для продукции с разворачиванием химических показателей
        """
        logger.info(f"Building requirements for material: {product.material.value}")
        requirements = []
        test_ids = set()

        # 1. Добавляем базовые требования из test_rules.json
        rules = self.loader.get_rules()
        logger.info(f"Loaded {len(rules)} rules from test_rules.json")

        for rule in rules:
            if self._is_rule_applicable(rule, product, layer):
                logger.info(f"Rule {rule.id} is applicable")
                for test_id in rule.result.tests:
                    logger.info(f"  Processing test_id: {test_id}")

                    # Базовые тесты добавляем всегда (независимо от материала)
                    if test_id in ["air_permeability", "electrostatic_field", "hygroscopicity"]:
                        if test_id not in test_ids:
                            test_ids.add(test_id)
                            req = self._create_test_requirement(test_id, environment)
                            if req:
                                req.environment = None
                                requirements.append(req)
                                logger.info(f"    Added base test: {test_id}")
                        continue

                    # Состав сырья - с динамическим подбором методов
                    if test_id == "composition_check":
                        if test_id not in test_ids:
                            test_ids.add(test_id)
                            # Получаем методы для состава
                            comp_methods = self._get_composition_methods(product)
                            req = TestRequirement(
                                id=test_id,
                                name="Состав сырья",
                                unit="",
                                appendix="ст.11 п.2",
                                description="Соответствие фактического процентного состава сырья указанному в маркировке",
                                environment=None,
                                category="other",
                                methods=comp_methods
                            )
                            requirements.append(req)
                            logger.info(f"    Added composition_check with {len(comp_methods)} methods")
                        continue

                    # Индекс токсичности и интенсивность запаха - без среды
                    if test_id in ["toxicity_index_water", "toxicity_index_air", "odor_intensity"]:
                        if test_id not in test_ids:
                            test_ids.add(test_id)
                            req = self._create_test_requirement(test_id, environment)
                            if req:
                                req.environment = None
                                requirements.append(req)
                                logger.info(f"    Added test: {test_id}")
                        continue

                    # Устойчивость окраски - без среды
                    if test_id in ["color_fastness_sweat", "color_fastness_water",
                                   "color_fastness_washing", "color_fastness_dry", "color_fastness_wet",
                                   "color_fastness_sea_water"]:
                        if test_id not in test_ids:
                            test_ids.add(test_id)
                            req = self._create_test_requirement(test_id, environment)
                            if req:
                                req.environment = None
                                requirements.append(req)
                                logger.info(f"    Added test: {test_id}")
                        continue

                    if test_id not in test_ids:
                        test_ids.add(test_id)

                        # Проверяем, является ли тест химическим (водная или воздушная среда)
                        if test_id == "chemical_water_environment":
                            logger.info(f"  Expanding chemical_water_environment for {product.material.value}")
                            # Разворачиваем в конкретные вещества для водной среды
                            substances = self.material_handler.get_substances(
                                product.material, TestEnvironment.WATER
                            )
                            logger.info(f"  Found {len(substances)} substances for water environment")
                            for substance in substances:
                                # Определяем ID для поиска метода
                                substance_name = substance.get("name", "")
                                test_id_chem = self._get_test_id_for_substance(substance_name, TestEnvironment.WATER)
                                if test_id_chem not in test_ids:
                                    test_ids.add(test_id_chem)
                                    req = self._create_chemical_requirement(substance, TestEnvironment.WATER)
                                    if req:
                                        requirements.append(req)
                                        logger.info(f"    Added: {substance_name} (ID: {test_id_chem})")

                        elif test_id == "chemical_air_environment":
                            logger.info(f"  Expanding chemical_air_environment for {product.material.value}")
                            # Разворачиваем в конкретные вещества для воздушной среды
                            substances = self.material_handler.get_substances(
                                product.material, TestEnvironment.AIR
                            )
                            logger.info(f"  Found {len(substances)} substances for air environment")
                            for substance in substances:
                                substance_name = substance.get("name", "")
                                test_id_chem = self._get_test_id_for_substance(substance_name, TestEnvironment.AIR)
                                if test_id_chem not in test_ids:
                                    test_ids.add(test_id_chem)
                                    req = self._create_chemical_requirement(substance, TestEnvironment.AIR)
                                    if req:
                                        requirements.append(req)
                                        logger.info(f"    Added: {substance_name} (ID: {test_id_chem})")

                        elif test_id == "volatile_substances":
                            logger.info(f"  Expanding volatile_substances for {product.material.value}")
                            # Добавляем летучие вещества из Приложения 4 (только для воздушной среды)
                            appendix_4_data = self.loader.get("appendix_4_rules", {})
                            substances = appendix_4_data.get("substances", [])
                            logger.info(f"  Found {len(substances)} volatile substances")
                            for substance in substances:
                                substance_id = f"volatile_{substance['name'].lower().replace(' ', '_').replace('(', '').replace(')', '').replace('ё', 'e')}"
                                if substance_id not in test_ids:
                                    test_ids.add(substance_id)
                                    req = self._create_volatile_requirement(substance)
                                    if req:
                                        requirements.append(req)
                                        logger.info(f"    Added volatile: {substance['name']} (ID: {substance_id})")

                        else:
                            # Обычный тест
                            req = self._create_test_requirement(test_id, environment)
                            if req:
                                requirements.append(req)
                                logger.info(f"    Added test: {test_id}")

        # 2. Добавляем формальдегид если есть слой и он еще не добавлен
        if layer and layer != Layer.NOT_APPLICABLE:
            formaldehyde_norm = self.layer_handler.get_formaldehyde_norm(layer)
            if formaldehyde_norm:
                test_id = f"formaldehyde_{formaldehyde_norm}"
                if test_id not in test_ids:
                    test_ids.add(test_id)
                    req = self._create_formaldehyde_requirement(formaldehyde_norm)
                    if req:
                        requirements.append(req)
                        logger.info(f"    Added formaldehyde: {test_id}")

        logger.info(f"Total requirements for {product.material.value}: {len(requirements)}")
        logger.info(f"Requirements IDs: {[r.id for r in requirements]}")
        return requirements

    def _is_rule_applicable(self, rule, product: ProductCharacteristics, layer: Optional[Layer]) -> bool:
        """Проверяет, применимо ли правило к продукции"""
        condition = rule.condition

        # Проверяем группу
        if condition.group and condition.group != product.group:
            return False

        # Проверяем слой
        if condition.layer is not None and layer is not None:
            if condition.layer != layer:
                return False

        # Проверяем материал
        if condition.material and product.material not in condition.material:
            return False

        # Проверяем тип (для специальных правил, например, swimwear)
        if condition.type:
            if condition.type == "swimwear":
                swimwear_keywords = ["купальник", "плавки", "бикини", "слип", "бордшорты", "пляжный"]
                if not any(kw in product.name.lower() for kw in swimwear_keywords):
                    return False

        return True

    def _get_test_id_for_substance(self, substance_name: str, environment: TestEnvironment) -> str:
        """
        Определяет ID для химического вещества по его названию и среде
        Использует транслитерацию для генерации латиницей
        """
        # Карта для тяжелых металлов
        heavy_metals_map = {
            "Кобальт (Co)": "heavy_metals_cobalt",
            "Медь (Cu)": "heavy_metals_copper",
            "Мышьяк (As)": "heavy_metals_arsenic",
            "Никель (Ni)": "heavy_metals_nickel",
            "Общий хром (Cr)": "heavy_metals_chromium",
            "Свинец (Pb)": "heavy_metals_lead",
            "Кадмий (Cd)": "heavy_metals_cadmium",
            "Ртуть (Hg)": "heavy_metals_mercury",
            "Цинк (Zn)": "heavy_metals_zinc"
        }

        if substance_name in heavy_metals_map:
            return heavy_metals_map[substance_name]

        # Карта транслитерации для всех веществ
        translit_map = {
            "Бензол": "benzene",
            "Ацетальдегид": "acetaldehyde",
            "Толуол": "toluene",
            "Диметилтерефталат": "dimethylterephthalate",
            "Ацетон": "acetone",
            "Этиленгликоль": "ethylene_glycol",
            "Акрилонитрил": "acrylonitrile",
            "Диметилформамид": "dimethylformamide",
            "Капролактам": "caprolactam",
            "Гексаметилендиамин": "hexamethylenediamine",
            "Винилацетат": "vinyl_acetate",
            "Хлорэтэн (винилхлорид)": "vinyl_chloride",
            "Толуилендиизоцианат": "toluenediisocyanate",
            "Спирт метиловый": "methyl_alcohol",
            "Спирт бутиловый": "butyl_alcohol",
            "Фенол": "phenol",
            "Стирол": "styrene",
            "Метилакрилат": "methyl_acrylate",
            "Метилметакрилат": "methyl_methacrylate",
            "Ксилолы (смесь изомеров)": "xylenes",
            "Тиурам Е": "thiuram",
            "Тиурам E": "thiuram",
            "Дибутилфталат": "dibutyl_phthalate",
            "Диоктилфталат": "dioctyl_phthalate",
            "Массовая доля водовымываемого хрома (VI)": "chromium_vi",
            "Массовая доля водовымываемого хрома": "chromium_vi"
        }

        env_str = "water" if environment == TestEnvironment.WATER else "air"

        if substance_name in translit_map:
            return f"chemical_{env_str}_{translit_map[substance_name]}"

        # Fallback: очищаем имя
        clean_name = substance_name.lower().replace(' ', '_').replace('(', '').replace(')', '').replace(',', '').replace('ё', 'e')
        return f"chemical_{env_str}_{clean_name}"

    def _create_test_requirement(self, test_id: str, environment: Optional[TestEnvironment]) -> Optional[TestRequirement]:
        """Создает требование из справочника"""
        if test_id not in self.test_reference:
            logger.warning(f"Test {test_id} not found in reference")
            return None

        test_data = self.test_reference[test_id]

        # Определяем категорию
        category = "other"
        if "химическ" in test_data.get("description", "") or "химическ" in test_data.get("name", ""):
            category = "chemical"
        elif "гигроскопич" in test_data.get("name", "") or "воздухопрониц" in test_data.get("name", ""):
            category = "biological"
        elif "прочность" in test_data.get("name", "") or "крепл" in test_data.get("name", ""):
            category = "mechanical"

        return TestRequirement(
            id=test_id,
            name=test_data.get("name", test_id),
            unit=test_data.get("unit"),
            appendix=test_data.get("appendix"),
            description=test_data.get("description"),
            environment=environment,
            category=category
        )

    def _create_chemical_requirement(self, substance: Dict[str, Any], environment: TestEnvironment) -> Optional[TestRequirement]:
        """
        Создает требование для химического вещества с нормативом из material_rules.json
        """
        norm_value = substance.get("norm")
        if norm_value is None or norm_value == "not_allowed":
            return None

        unit = substance.get("unit", 'мг/дм³' if environment == TestEnvironment.WATER else 'мг/м³')
        substance_name = substance.get("name", "Неизвестное вещество")

        # Определяем ID для поиска метода
        test_id = self._get_test_id_for_substance(substance_name, environment)

        try:
            norm = TestNorm(
                value=float(norm_value) if isinstance(norm_value, (int, float)) else 0,
                operator="not_more",
                unit=unit
            )
        except (ValueError, TypeError):
            norm = None

        return TestRequirement(
            id=test_id,
            name=substance_name,
            unit=unit,
            appendix="3",
            description=f"Содержание {substance_name} в {environment.value} среде",
            environment=environment,
            category="chemical",
            norm=norm
        )

    def _create_volatile_requirement(self, substance: Dict[str, Any]) -> TestRequirement:
        """Создает требование для летучего вещества из Приложения 4"""
        return TestRequirement(
            id=f"volatile_{substance['name'].lower().replace(' ', '_').replace('(', '').replace(')', '').replace('ё', 'e')}",
            name=substance['name'],
            unit="мг/м³",
            appendix="4",
            description=f"Содержание {substance['name']} в воздушной среде (норма {substance['norm']} мг/м³)",
            environment=TestEnvironment.AIR,
            category="chemical",
            norm=TestNorm(
                value=float(substance['norm']),
                operator="not_more",
                unit="мг/м³"
            )
        )

    def _create_formaldehyde_requirement(self, norm: int) -> TestRequirement:
        """Создает требование для формальдегида"""
        return TestRequirement(
            id=f"formaldehyde_{norm}",
            name="Содержание свободного формальдегида",
            unit="мкг/г",
            appendix="2",
            description=f"Содержание свободного формальдегида (норма {norm} мкг/г)",
            environment=None,
            category="chemical",
            norm=TestNorm(
                value=float(norm),
                operator="not_more",
                unit="мкг/г"
            )
        )

    def _determine_layer_from_product_name(self, name: str) -> Layer:
        """Определяет слой по названию продукции (упрощенная логика)"""
        name_lower = name.lower()

        # Признаки 1-го слоя
        layer_1_keywords = ["белье", "нательное", "постельное", "корсет", "купальн",
                           "носки", "чулки", "колготки", "платок", "носовой"]

        # Признаки 3-го слоя
        layer_3_keywords = ["пальто", "куртка", "плащ", "полупальто", "на подкладке"]

        for keyword in layer_3_keywords:
            if keyword in name_lower:
                return Layer.THIRD

        for keyword in layer_1_keywords:
            if keyword in name_lower:
                return Layer.FIRST

        # По умолчанию 2-й слой
        return Layer.SECOND

    def _determine_environment_for_group(self, group: ProductGroup, product: ProductCharacteristics) -> Optional[TestEnvironment]:
        """Определяет среду испытаний для группы продукции"""
        if group == ProductGroup.FOOTWEAR:
            # Для обуви определяем по подтипу
            subtype = product.footwear_subtype or ""
            if any(x in subtype.lower() for x in ["домашн", "летн", "пляжн"]):
                return TestEnvironment.WATER
            return TestEnvironment.AIR

        if group == ProductGroup.LEATHER_FUR:
            return TestEnvironment.AIR

        if group == ProductGroup.CARPETS:
            return TestEnvironment.AIR

        return None