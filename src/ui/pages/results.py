"""
Страница отображения результатов
"""

import streamlit as st
from typing import Dict, Any

from src.data.models import TestResult
from src.ui.translations import get_group_name_ru, get_cert_type_ru


def render_results(result: TestResult, aggregated: Dict, materials: list, auto_detected: bool, aggregator) -> None:
    """Рендерит результаты экспертизы"""

    st.divider()
    st.header("📊 Результаты экспертизы")

    # Информация
    if auto_detected:
        st.info(f"**🤖 Группа и слой определены автоматически**")
    st.info(f"**Материалы изделия:** {', '.join(materials)}")

    # Метрики
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("Группа", get_group_name_ru(result.group.value))
    with col2:
        st.metric("Слой", f"{result.layer.value}" if result.layer else "—")
    with col3:
        st.metric("Форма оценки", get_cert_type_ru(result.certification_type.value))
    with col4:
        if result.test_environment:
            env_name = "Водная" if result.test_environment.value == "water" else "Воздушная"
            st.metric("Среда", env_name)
        else:
            st.metric("Среда", "—")

    st.divider()

    requirements = aggregated["requirements"]

    # Вкладки
    tabs = st.tabs(["📋 Все требования", "🧬 Биологические", "🧪 Химические", "⚙️ Механические", "📝 Примечания"])

    with tabs[0]:
        _render_all_requirements(result)

    with tabs[1]:
        _render_category_requirements(requirements.get("biological", []), "Биологические")

    with tabs[2]:
        _render_category_requirements(requirements.get("chemical", []), "Химические")

    with tabs[3]:
        _render_category_requirements(requirements.get("mechanical", []), "Механические")

    with tabs[4]:
        _render_notes(result)

    # Кнопка скачивания
    st.divider()
    _render_download_button(result, materials, auto_detected, aggregator)


def _render_all_requirements(result: TestResult) -> None:
    """Рендерит все требования в виде таблицы"""
    if not result.requirements:
        st.info("Требования не найдены")
        return

    table_data = []
    for req in result.requirements:
        row = {
            "Показатель": req.name,
            "Категория": req.category,
            "Единица": req.unit or "—",
            "Приложение": req.appendix or "—",
        }
        if req.norm:
            row["Норматив"] = f"{req.norm.value} {req.norm.unit or ''}"
        if req.environment:
            env_name = "Водная" if req.environment.value == "water" else "Воздушная"
            row["Среда"] = env_name
        table_data.append(row)

    st.dataframe(table_data, use_container_width=True)
    st.caption(f"Всего требований: {len(result.requirements)}")


def _render_category_requirements(items: list, category_name: str) -> None:
    """Рендерит требования по категориям"""
    if not items:
        st.info(f"{category_name} показатели не требуются")
        return

    for req in items:
        with st.container():
            st.markdown(f"**{req['name']}**")
            if req.get("unit"):
                st.caption(f"Единица: {req['unit']}")
            if req.get("appendix"):
                st.caption(f"Норматив: {req['appendix']}")
            if req.get("environment"):
                st.caption(f"Среда: {req['environment']}")
            if req.get("description"):
                st.caption(f"Описание: {req['description']}")
            st.divider()


def _render_notes(result: TestResult) -> None:
    """Рендерит примечания"""
    if result.notes:
        for note in list(set(result.notes)):
            st.markdown(f"- {note}")
    else:
        st.info("Примечания отсутствуют")


def _render_download_button(result: TestResult, materials: list, auto_detected: bool, aggregator) -> None:
    """Рендерит кнопку скачивания отчета"""
    md_report = aggregator.to_markdown(result)

    if auto_detected:
        md_report = md_report.replace(
            "## Основная информация",
            f"## Основная информация\n- **🤖 Группа и слой определены автоматически**\n- **Материалы изделия**: {', '.join(materials)}"
        )
    else:
        md_report = md_report.replace(
            "## Основная информация",
            f"## Основная информация\n- **Материалы изделия**: {', '.join(materials)}"
        )

    st.download_button(
        label="📥 Скачать отчет (Markdown)",
        data=md_report,
        file_name=f"result_{result.product_name}.md",
        mime="text/markdown"
    )