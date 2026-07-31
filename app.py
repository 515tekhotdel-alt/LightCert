"""
LightCert - Экспертная система по сертификации продукции легкой промышленности
Главный файл приложения Streamlit
"""

import streamlit as st
import sys
from pathlib import Path

# Добавляем путь к проекту
sys.path.insert(0, str(Path(__file__).parent))

from src.engine.rules_engine import RulesEngine
from src.engine.aggregator import ResultAggregator
from src.engine.product_matcher import ProductMatcher
from src.data.loader import KnowledgeBaseLoader
from src.data.models import ProductGroup, Layer, TestResult, CertificationType, TestEnvironment

from src.ui.translations import (
    get_group_name_ru,
    get_cert_type_ru,
    get_category_name_ru_tests,
    MATERIAL_OPTIONS
)
from src.ui.ui_components import (
    render_sidebar,
    render_product_input,
    render_additional_params
)

# Настройка страницы
st.set_page_config(
    page_title="LightCert - Эксперт по ТР ТС 017",
    page_icon="✅",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Заголовок
st.title("🛡️ LightCert")
st.subheader("Экспертная система по сертификации продукции легкой промышленности")
st.caption("ТР ТС 017/2011 \"О безопасности продукции легкой промышленности\"")
st.divider()

# Инициализация
@st.cache_resource
def init_engine():
    return RulesEngine()

@st.cache_resource
def init_aggregator():
    return ResultAggregator()

@st.cache_resource
def init_loader():
    return KnowledgeBaseLoader()

@st.cache_resource
def init_matcher():
    return ProductMatcher()

try:
    engine = init_engine()
    aggregator = init_aggregator()
    loader = init_loader()
    matcher = init_matcher()
except Exception as e:
    st.error(f"Ошибка инициализации: {e}")
    st.stop()

# Боковая панель
render_sidebar(loader)

# Основная форма
st.header("🔍 Ввод характеристик продукции")

# Поле ввода с автоподсказками
all_keywords = matcher.get_all_keywords()
product_name, group, layer, selected_materials = render_product_input(matcher, all_keywords)

# Дополнительные параметры
params = render_additional_params()

# Кнопка запуска
st.divider()

def process_product():
    """Обрабатывает введенные данные и выводит результат"""
    if not product_name:
        st.error("⚠️ Введите наименование продукции")
        return

    if not selected_materials:
        st.error("⚠️ Выберите хотя бы один материал")
        return

    all_requirements = []
    all_notes = set()
    all_exceptions = set()
    all_certification_types = set()
    all_environments = set()
    all_groups = set()
    all_layers = set()
    all_materials = []

    auto_detect_group = group == ""
    auto_detect_layer = layer == ""

    with st.spinner(f"🔄 Обработка для {len(selected_materials)} материалов..."):
        for material in selected_materials:
            product_data = {
                "name": product_name,
                "material": material,
                **params,
                "auto_detected": auto_detect_group or auto_detect_layer
            }

            if not auto_detect_group:
                product_data["group"] = group
            if not auto_detect_layer and layer:
                product_data["layer"] = int(layer)

            try:
                result = engine.process(product_data)
                all_requirements.extend(result.requirements)
                all_notes.update(result.notes)
                all_exceptions.update(result.exceptions_applied)
                all_certification_types.add(result.certification_type.value)
                if result.test_environment:
                    all_environments.add(result.test_environment.value)
                all_groups.add(result.group.value)
                if result.layer:
                    all_layers.add(result.layer.value)
                all_materials.append(material)
            except Exception as e:
                st.error(f"❌ Ошибка при обработке материала {MATERIAL_OPTIONS[material]}: {e}")

    if all_requirements:
        # Удаляем дубликаты
        unique_requirements = {}
        for req in all_requirements:
            if req.id not in unique_requirements:
                unique_requirements[req.id] = req
        final_requirements = list(unique_requirements.values())

        final_group = list(all_groups)[0] if all_groups else "textile"
        final_layer = list(all_layers)[0] if all_layers else None
        final_cert_type = "certification" if "certification" in all_certification_types else "declaration"
        final_environment = list(all_environments)[0] if all_environments else None

        final_result = TestResult(
            product_name=product_name,
            group=ProductGroup(final_group),
            layer=Layer(final_layer) if final_layer else None,
            material=selected_materials[0],
            certification_type=CertificationType(final_cert_type),
            test_environment=TestEnvironment(final_environment) if final_environment else None,
            requirements=final_requirements,
            exceptions_applied=list(all_exceptions),
            notes=list(all_notes)
        )

        st.session_state.result = final_result
        st.session_state.aggregated = aggregator.aggregate(final_result)
        st.session_state.materials = [MATERIAL_OPTIONS[m] for m in selected_materials]
        st.session_state.auto_detected = auto_detect_group or auto_detect_layer
        st.session_state.product_name = product_name

        st.success(f"✅ Найдено требований: {len(final_requirements)}")

if st.button("🚀 Получить требования", type="primary", use_container_width=True):
    process_product()

# Отображение результатов
def display_results():
    """Отображает результаты экспертизы"""
    result = st.session_state.result
    aggregated = st.session_state.aggregated
    materials = st.session_state.materials
    auto_detected = st.session_state.get("auto_detected", False)

    st.divider()
    st.header("📊 Результаты экспертизы")

    if auto_detected:
        st.info(f"**🤖 Группа и слой определены автоматически**")
    st.info(f"**Материалы изделия:** {', '.join(materials)}")

    # Информация о продукции (скрытая, только для справки)
    with st.expander("ℹ️ Информация о продукции", expanded=False):
        st.write(f"**Группа:** {get_group_name_ru(result.group.value)}")
        st.write(f"**Слой:** {result.layer.value if result.layer else '—'}")
        st.write(f"**Форма оценки:** {get_cert_type_ru(result.certification_type.value)}")
        if result.test_environment:
            env_name = "Водная" if result.test_environment.value == "water" else "Воздушная"
            st.write(f"**Среда:** {env_name}")

    st.divider()

    requirements = aggregated["requirements"]
    tabs = st.tabs(["📋 Все требования", "🧬 Биологические", "🧪 Химические", "⚙️ Механические", "📝 Примечания"])

    with tabs[0]:
        if result.requirements:
            table_data = []
            for req in result.requirements:
                row = {
                    "Показатель": req.name,
                    "Категория": get_category_name_ru_tests(req.category),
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
        else:
            st.info("Требования не найдены")

    for tab, key, label in [
        (tabs[1], "biological", "Биологические"),
        (tabs[2], "chemical", "Химические"),
        (tabs[3], "mechanical", "Механические")
    ]:
        with tab:
            items = requirements.get(key, [])
            if items:
                for req in items:
                    with st.container():
                        st.markdown(f"**{req['name']}**")
                        if req.get("unit"): st.caption(f"Единица: {req['unit']}")
                        if req.get("appendix"): st.caption(f"Норматив: {req['appendix']}")
                        if req.get("environment"): st.caption(f"Среда: {req['environment']}")
                        if req.get("description"): st.caption(f"Описание: {req['description']}")
                        st.divider()
            else:
                st.info(f"{label} показатели не требуются")

    with tabs[4]:
        if result.notes:
            for note in list(set(result.notes)):
                st.markdown(f"- {note}")
        else:
            st.info("Примечания отсутствуют")

    st.divider()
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
        file_name=f"result_{st.session_state.product_name}.md",
        mime="text/markdown"
    )

if "result" in st.session_state:
    display_results()

st.divider()
st.caption("© 2026 LightCert | Экспертная система по ТР ТС 017/2011")