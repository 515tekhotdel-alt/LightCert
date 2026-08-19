"""
UI компоненты для Streamlit
"""

import streamlit as st
from typing import List, Optional, Dict, Any, Callable
from src.engine.category_detector import CategoryDetector
from src.ui.translations import (
    GROUP_NAMES_RU,
    LAYER_OPTIONS,
    MATERIAL_OPTIONS,
    PRODUCT_TYPE_NAMES_RU,
    get_category_name_ru,
    get_group_name_ru,
    get_product_type_ru
)
from src.engine.composition_parser import CompositionParser


def render_sidebar(loader) -> None:
    """Рендерит боковую панель"""
    with st.sidebar:
        st.header("📋 Информация")
        st.info("""
        **LightCert** помогает определить:
        - ✅ Обязательные показатели испытаний
        - ✅ Требуемые нормативы
        - ✅ Форму оценки соответствия
        - ✅ Среду испытаний
        """)

        st.divider()
        st.header("📚 Справочники")
        try:
            classification = loader.get_classification()
            if classification:
                groups = classification.get("product_groups", {})
                layers = classification.get("layers", {})
                materials = classification.get("material_types", {})
                st.write(f"**Групп:** {len(groups)}")
                st.write(f"**Слоев:** {len(layers)}")
                st.write(f"**Материалов:** {len(materials)}")
        except Exception as e:
            st.warning(f"Не удалось загрузить справочники: {e}")


def render_product_input(matcher, all_keywords: List[str]) -> tuple:
    """
    Рендерит поле ввода продукции с автоподсказками и парсингом состава

    Returns:
        tuple: (product_name, group, layer, selected_materials, auto_detected_materials, product_type)
    """
    # Создаем детектор для определения категории
    detector = CategoryDetector()
    parser = CompositionParser()

    # Инициализация состояния
    if "product_name_input" not in st.session_state:
        st.session_state.product_name_input = ""
    if "selected_product" not in st.session_state:
        st.session_state.selected_product = ""
    if "auto_materials" not in st.session_state:
        st.session_state.auto_materials = []
    if "auto_product_type" not in st.session_state:
        st.session_state.auto_product_type = None
    if "last_parsed_name" not in st.session_state:
        st.session_state.last_parsed_name = ""
    if "last_parsed_materials" not in st.session_state:
        st.session_state.last_parsed_materials = []

    col1, col2, col3, col4 = st.columns(4)

    with col1:
        # Если есть выбранное значение из кнопки, обновляем поле
        if st.session_state.selected_product:
            st.session_state.product_name_input = st.session_state.selected_product
            st.session_state.selected_product = ""

        # Поле ввода
        product_name = st.text_input(
            "📝 Наименование и состав продукции",
            value=st.session_state.product_name_input,
            placeholder="Например: Футболка, 80% хлопок 15% полиэстер 5% эластан",
            key="product_name_input",
            help="Введите название продукции и её состав.\n\n"
                 "Примеры:\n"
                 "- Футболка, 80% хлопок 15% полиэстер 5% эластан\n"
                 "- Носки мужские, состав: 80% хлопок, 15% полиамид, 5% эластан\n"
                 "- Платье женское (100% хлопок)\n\n"
                 "⚠️ Проценты указывать не обязательно! Система определит материалы по ключевым словам.\n"
                 "Например: 'Футболка хлопок полиэстер эластан' — тоже сработает."
        )

        # Автоматический парсинг состава
        if product_name and len(product_name) > 3:
            # Проверяем: изменилось имя ИЛИ last_parsed_name пустой (после сброса)
            if (product_name != st.session_state.last_parsed_name or
                not st.session_state.last_parsed_name):

                extracted_name, materials = parser.extract_and_parse(product_name)

                if materials:
                    st.session_state.auto_materials = materials
                    st.session_state.last_parsed_name = product_name
                    st.session_state.last_parsed_materials = materials

                    material_names = []
                    for mat_type in materials:
                        info = parser.get_material_info(mat_type)
                        if info:
                            material_names.append(info.get("name", mat_type))
                    if material_names:
                        st.caption(f"🔍 Найдено в составе: {', '.join(material_names)}")
                else:
                    composition = parser.extract_composition(product_name)
                    if composition:
                        st.warning("⚠️ Не удалось распознать материалы из состава. Проверьте написание.")
            else:
                # Если имя не изменилось, но материалы уже есть в сессии — показываем их
                if st.session_state.get("auto_materials"):
                    materials = st.session_state.auto_materials
                    material_names = []
                    for mat_type in materials:
                        info = parser.get_material_info(mat_type)
                        if info:
                            material_names.append(info.get("name", mat_type))
                    if material_names:
                        st.caption(f"🔍 Найдено в составе: {', '.join(material_names)}")

        # Показываем подсказки при вводе 2+ символов
        if product_name and len(product_name) >= 2:
            searchterm_lower = product_name.lower()
            suggestions = []
            for keyword in all_keywords:
                if searchterm_lower in keyword.lower():
                    suggestions.append(keyword)
                    if len(suggestions) >= 10:
                        break

            if suggestions:
                st.caption("💡 Возможные варианты:")
                for i, suggestion in enumerate(suggestions[:10]):
                    button_key = f"suggest_btn_{i}_{hash(suggestion)}"
                    if st.button(
                            suggestion,
                            key=button_key,
                            use_container_width=True,
                            type="secondary"
                    ):
                        st.session_state.selected_product = suggestion
                        st.rerun()

        # Показываем предполагаемую категорию
        if product_name and len(product_name) > 2:
            clean_name = parser.extract_product_name(product_name) or product_name
            matched = detector.detect_category(clean_name)
            if matched:
                category_key, group, layer = matched
                group_name = get_group_name_ru(group.value) if group else "не определена"
                category_name_ru = get_category_name_ru(category_key)
                layer_text = f", слой {layer.value}" if layer else ""
                st.success(f"🔍 Предполагаемая категория: **{category_name_ru}** (группа: {group_name}{layer_text})")
            else:
                matched_old = matcher.match_category(clean_name)
                if matched_old:
                    category_key, group, layer = matched_old
                    group_name = get_group_name_ru(group.value) if group else "не определена"
                    category_name_ru = get_category_name_ru(category_key)
                    layer_text = f", слой {layer.value}" if layer else ""
                    st.success(f"🔍 Предполагаемая категория: **{category_name_ru}** (группа: {group_name}{layer_text})")
                else:
                    st.warning("⚠️ Не удалось определить категорию")

        # Определяем группу автоматически
        auto_group = None
        if product_name and len(product_name) > 2:
            clean_name = parser.extract_product_name(product_name) or product_name
            matched = detector.detect_category(clean_name)
            if matched:
                auto_group = matched[1].value if matched[1] else None
            else:
                matched_old = matcher.match_category(clean_name)
                if matched_old:
                    auto_group = matched_old[1].value if matched_old[1] else None

        group_options = dict(GROUP_NAMES_RU)
        group_keys = list(group_options.keys())
        if auto_group and auto_group in group_options:
            group_keys = [auto_group] + [k for k in group_options.keys() if k != auto_group]

        group = st.selectbox(
            "🏷️ Группа продукции",
            options=group_keys,
            format_func=lambda x: group_options[x],
            help="Группа определена автоматически, вы можете изменить при необходимости"
        )

    with col2:
        if group == "textile":
            layer_options = {"": "Выберите слой", **LAYER_OPTIONS}
            layer = st.selectbox(
                "👕 Слой одежды",
                options=list(layer_options.keys()),
                format_func=lambda x: layer_options[x],
                help="Выберите слой одежды"
            )
            if layer == "":
                layer = None
        else:
            layer = None
            st.info("Для данной группы слой не определяется")

    with col3:
        auto_materials = st.session_state.get("auto_materials", [])
        default_materials = []
        if auto_materials:
            available_options = list(MATERIAL_OPTIONS.keys())
            for mat in auto_materials:
                if mat in available_options:
                    default_materials.append(mat)

        selected_materials = st.multiselect(
            "🧵 Типы материалов",
            options=list(MATERIAL_OPTIONS.keys()),
            default=default_materials,
            format_func=lambda x: MATERIAL_OPTIONS[x],
            help="Выберите один или несколько материалов (автоматически выбраны из состава)"
        )

        if not selected_materials:
            st.warning("⚠️ Выберите хотя бы один материал")
        if selected_materials:
            st.caption(f"Выбрано: {', '.join([MATERIAL_OPTIONS[m] for m in selected_materials])}")

    with col4:
        auto_product_type = None
        product_type_detected = False

        if product_name and len(product_name) > 2:
            # Для определения типа используем ПОЛНОЕ название
            clean_name = product_name
            normalized_words = detector.get_normalized_words(clean_name)

            # ============================================================
            # РАСШИРЕННЫЕ СПИСКИ
            # ============================================================
            knit_keywords = [
                "трикотаж", "вязан", "свитер", "джемпер", "пуловер",
                "фуфайка", "майка", "колготки", "носки", "чулки",
                "гетры", "водолазка", "лонгслив", "топ", "ползунки", "распашонка",
                "кардиган", "болеро", "кальсоны", "тельняшка", "борцовка"
            ]

            woven_keywords = [
                # Явные указания типа
                "швейное", "швейный", "швейная", "швейные", "тканое", "тканый",
                # Белье постельное
                "простыня", "наволочка", "пододеяльник", "пододеяльники", "белье постельное",
                # Белье столовое
                "скатерть", "салфетка", "полотенце",
                # Текстильная галантерея
                "штора", "гардина", "портьера", "занавеска", "покрывало", "плед",
                # Одежда из тканых материалов
                "пальто", "плащ", "брюки", "юбка", "блузка", "рубашка", "сорочка",
                "пиджак", "жакет", "костюм", "платье", "сарафан", "халат", "фартук",
                "комбинезон", "полукомбинезон", "боди"
            ]

            for word in normalized_words:
                if word in knit_keywords:
                    auto_product_type = "knit"
                    product_type_detected = True
                    st.session_state.auto_product_type = "knit"
                    break
                if word in woven_keywords:
                    auto_product_type = "woven"
                    product_type_detected = True
                    st.session_state.auto_product_type = "woven"
                    break

        if not product_type_detected:
            auto_product_type = st.session_state.get("auto_product_type", None)

        product_type_options = {
            "": "Автоопределение",
            "knit": "Трикотажное",
            "woven": "Швейное (тканое)"
        }

        type_keys = list(product_type_options.keys())

        if auto_product_type and auto_product_type in type_keys:
            default_type = auto_product_type
            st.caption(f"🔍 Определено: {product_type_options.get(auto_product_type, '')}")
        else:
            default_type = ""
            if product_name and len(product_name) > 2:
                st.warning("⚠️ Не удалось определить тип изделия, выберите вручную")

        product_type = st.selectbox(
            "📌 Тип изделия",
            options=type_keys,
            format_func=lambda x: product_type_options[x],
            index=type_keys.index(default_type) if default_type in type_keys else 0,
            help="Тип изделия (трикотажное или швейное). Автоопределение по названию."
        )

        if product_type:
            st.session_state.auto_product_type = product_type

    return product_name, group, layer, selected_materials, auto_materials, product_type


def render_additional_params() -> dict:
    """Рендерит дополнительные параметры"""
    st.subheader("⚙️ Дополнительные параметры")
    col4, col5, col6 = st.columns(3)

    with col4:
        is_sport = st.checkbox("🏃 Спортивное назначение")
        is_summer = st.checkbox("☀️ Летнее изделие")

    with col5:
        is_table_linen = st.checkbox("🍽️ Столовое/кухонное белье")
        is_autumn_winter = st.checkbox("❄️ Осенне-зимний ассортимент")

    with col6:
        is_denim_dark = st.checkbox("👖 Джинсовая ткань темного тона")

    return {
        "is_sport": is_sport,
        "is_summer": is_summer,
        "is_table_linen": is_table_linen,
        "is_autumn_winter": is_autumn_winter,
        "is_denim_dark": is_denim_dark
    }