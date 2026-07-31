"""
UI компоненты для Streamlit
"""

import streamlit as st
from typing import List, Optional, Dict, Any, Callable
from streamlit_searchbox import st_searchbox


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
    Рендерит поле ввода продукции с автоподсказками

    Returns:
        tuple: (product_name, group, layer, selected_materials)
    """
    col1, col2, col3 = st.columns(3)

    with col1:
        # Функция поиска для st_searchbox
        def search_products(searchterm: str) -> List[str]:
            if not searchterm or len(searchterm) < 2:
                return []

            searchterm_lower = searchterm.lower()
            results = []
            for keyword in all_keywords:
                if searchterm_lower in keyword.lower():
                    results.append(keyword)
                    if len(results) >= 20:
                        break
            results.sort(key=lambda x: len(x))
            return results

        product_name = st_searchbox(
            search_products,
            placeholder="Начните вводить название...",
            label="📝 Наименование продукции",
            key="product_searchbox",
            debounce=200,
            clear_on_submit=False,
            edit_after_submit="new-query"
        )

        # Показываем предполагаемую категорию
        if product_name and len(product_name) > 2:
            matched = matcher.match_category(product_name)
            if matched:
                from src.ui.translations import get_category_name_ru, get_group_name_ru
                category_key, group, layer = matched
                group_name = get_group_name_ru(group.value) if group else "не определена"
                category_name_ru = get_category_name_ru(category_key)
                layer_text = f", слой {layer.value}" if layer else ""
                st.success(f"🔍 Предполагаемая категория: **{category_name_ru}** (группа: {group_name}{layer_text})")
            else:
                st.warning("⚠️ Не удалось определить категорию")

        from src.ui.translations import GROUP_NAMES_RU

        # Определяем группу автоматически
        auto_group = None
        if product_name and len(product_name) > 2:
            matched = matcher.match_category(product_name)
            if matched:
                auto_group = matched[1].value if matched[1] else None

        # Опции для выбора группы (без "Автоопределение")
        group_options = dict(GROUP_NAMES_RU)

        # Если группа определена автоматически, ставим её первой
        default_index = 0
        if auto_group and auto_group in group_options:
            group_keys = [auto_group] + [k for k in group_options.keys() if k != auto_group]
        else:
            group_keys = list(group_options.keys())

        group = st.selectbox(
            "🏷️ Группа продукции",
            options=group_keys,
            format_func=lambda x: group_options[x],
            help="Группа определена автоматически, вы можете изменить при необходимости"
        )

    with col2:
        from src.ui.translations import LAYER_OPTIONS
        if group == "textile":
            # Добавляем пустой вариант в начало списка
            layer_options = {"": "Выберите слой", **LAYER_OPTIONS}
            layer = st.selectbox(
                "👕 Слой одежды",
                options=list(layer_options.keys()),
                format_func=lambda x: layer_options[x],
                help="Выберите слой одежды"
            )
            # Если выбран пустой вариант - возвращаем None
            if layer == "":
                layer = None
        else:
            layer = None
            st.info("Для данной группы слой не определяется")


    with col3:
        from src.ui.translations import MATERIAL_OPTIONS
        selected_materials = st.multiselect(
            "🧵 Типы материалов",
            options=list(MATERIAL_OPTIONS.keys()),
            format_func=lambda x: MATERIAL_OPTIONS[x],
            help="Выберите один или несколько материалов"
        )
        if not selected_materials:
            st.warning("⚠️ Выберите хотя бы один материал")
        if selected_materials:
            st.caption(f"Выбрано: {', '.join([MATERIAL_OPTIONS[m] for m in selected_materials])}")

    return product_name, group, layer, selected_materials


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