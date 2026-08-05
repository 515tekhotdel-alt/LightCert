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
    get_category_name_ru,
    get_group_name_ru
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
        tuple: (product_name, group, layer, selected_materials, auto_detected_materials)
    """
    # Создаем детектор для определения категории
    detector = CategoryDetector()
    parser = CompositionParser()

    col1, col2, col3 = st.columns(3)

    with col1:
        # Инициализация состояния для поля ввода
        if "product_name_input" not in st.session_state:
            st.session_state.product_name_input = ""
        if "selected_product" not in st.session_state:
            st.session_state.selected_product = ""
        if "auto_materials" not in st.session_state:
            st.session_state.auto_materials = []

        # Если есть выбранное значение из кнопки, обновляем поле
        if st.session_state.selected_product:
            st.session_state.product_name_input = st.session_state.selected_product
            st.session_state.selected_product = ""

        # Поле ввода с автоподсказками через text_input + кнопки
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
        auto_materials = []
        if product_name and len(product_name) > 3:
            # Извлекаем название и материалы
            extracted_name, materials = parser.extract_and_parse(product_name)

            # Если название изменилось, обновляем его в сессии
            if extracted_name and extracted_name != product_name:
                # Не обновляем автоматически, чтобы пользователь мог редактировать
                pass

            # Сохраняем найденные материалы
            if materials:
                auto_materials = materials
                st.session_state.auto_materials = materials

                # Показываем найденные материалы
                material_names = []
                for mat_type in materials:
                    info = parser.get_material_info(mat_type)
                    if info:
                        material_names.append(info.get("name", mat_type))
                if material_names:
                    st.caption(f"🔍 Найдено в составе: {', '.join(material_names)}")
            else:
                # Проверяем, есть ли состав в тексте
                composition = parser.extract_composition(product_name)
                if composition:
                    st.warning("⚠️ Не удалось распознать материалы из состава. Проверьте написание.")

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
            # Извлекаем чистое название для определения категории
            clean_name = parser.extract_product_name(product_name) or product_name
            matched = detector.detect_category(clean_name)
            if matched:
                category_key, group, layer = matched
                group_name = get_group_name_ru(group.value) if group else "не определена"
                category_name_ru = get_category_name_ru(category_key)
                layer_text = f", слой {layer.value}" if layer else ""
                st.success(f"🔍 Предполагаемая категория: **{category_name_ru}** (группа: {group_name}{layer_text})")
            else:
                # Если не найдено, пробуем через старый матчер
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

        # Опции для выбора группы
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
        # Используем автоматически найденные материалы, если они есть
        auto_materials = st.session_state.get("auto_materials", [])

        # Если есть автоматически найденные материалы, выделяем их в мультиселекте
        default_materials = []
        if auto_materials:
            # Проверяем, что найденные материалы есть в списке опций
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

    return product_name, group, layer, selected_materials, auto_materials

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