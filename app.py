"""
LightCert - Экспертная система по сертификации продукции легкой промышленности
Главный файл приложения Streamlit
"""

import streamlit as st
import sys
import json
from pathlib import Path

# Добавляем путь к проекту
sys.path.insert(0, str(Path(__file__).parent))

from src.engine.rules_engine import RulesEngine
from src.engine.aggregator import ResultAggregator
from src.engine.product_matcher import ProductMatcher
from src.data.loader import KnowledgeBaseLoader
from src.data.models import ProductGroup, Layer, TestResult, CertificationType, TestEnvironment, MaterialType

from src.ui.translations import (
    get_group_name_ru,
    get_cert_type_ru,
    get_category_name_ru_tests,
    MATERIAL_OPTIONS
)
from src.ui.ui_components import (
    render_product_input,
    render_additional_params
)

# Настройка страницы
st.set_page_config(
    page_title="LightCert - Эксперт по ТР ТС 017",
    page_icon="✅",
    layout="wide",
    initial_sidebar_state="collapsed"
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

@st.cache_resource
def load_method_mapping():
    """Загружает словарь методов"""
    try:
        path = Path(__file__).parent / "src" / "data" / "knowledge_base" / "method_mapping.json"
        if path.exists():
            with open(path, 'r', encoding='utf-8') as f:
                data = json.load(f)
                return data.get("mapping", {})
        else:
            return {}
    except Exception as e:
        st.warning(f"Не удалось загрузить методы: {e}")
        return {}

try:
    engine = init_engine()
    aggregator = init_aggregator()
    loader = init_loader()
    matcher = init_matcher()
    method_mapping = load_method_mapping()
except Exception as e:
    st.error(f"Ошибка инициализации: {e}")
    st.stop()

# Инициализация состояния
if "last_product_name" not in st.session_state:
    st.session_state.last_product_name = ""

# ============================================================
# Функция обработки (определена ДО кнопок)
# ============================================================
def process_product():
    """Обрабатывает введенные данные и выводит результат"""
    if not product_name:
        st.error("⚠️ Введите наименование продукции")
        return

    if not selected_materials:
        st.error("⚠️ Выберите хотя бы один материал")
        return

    if group == "textile" and not layer:
        st.error("⚠️ Выберите слой одежды")
        return

    all_requirements = []
    all_notes = set()
    all_exceptions = set()
    all_certification_types = set()
    all_environments = set()
    all_groups = set()
    all_layers = set()
    all_materials = []

    with st.spinner(f"🔄 Обработка для {len(selected_materials)} материалов..."):
        for material in selected_materials:
            product_data = {
                "name": product_name,
                "material": material,
                "group": group,
                "product_type": product_type if product_type else None,
                "is_sport": params.get("is_sport", False),
                "is_summer": params.get("is_summer", False),
                "is_table_linen": params.get("is_table_linen", False),
                "is_autumn_winter": params.get("is_autumn_winter", False),
                "is_denim_dark": params.get("is_denim_dark", False),
                "auto_detected": False
            }

            if layer:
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
            material=MaterialType(selected_materials[0]) if selected_materials else None,
            certification_type=CertificationType(final_cert_type),
            test_environment=TestEnvironment(final_environment) if final_environment else None,
            requirements=final_requirements,
            exceptions_applied=list(all_exceptions),
            notes=list(all_notes)
        )

        st.session_state.result = final_result
        st.session_state.aggregated = aggregator.aggregate(final_result)
        # СОХРАНЯЕМ ВСЕ МАТЕРИАЛЫ (не только первый)
        st.session_state.materials = [MATERIAL_OPTIONS[m] for m in selected_materials]
        st.session_state.material_types = selected_materials  # ← ДОБАВИТЬ для Excel
        st.session_state.product_name = product_name


        st.success(f"✅ Найдено требований: {len(final_requirements)}")

# ============================================================
# Основная форма
# ============================================================
st.header("🔍 Ввод характеристик продукции")

# Поле ввода с автоподсказками и парсингом состава
from src.engine.category_detector import CategoryDetector
from src.engine.composition_parser import CompositionParser
detector = CategoryDetector()
parser = CompositionParser()

# Получаем ключевые слова для автоподсказок
all_keywords = matcher.get_all_keywords()
all_keywords.extend(detector.get_all_keywords())
all_keywords = sorted(set(all_keywords))

# Рендерим форму ввода
product_name, group, layer, selected_materials, auto_materials, product_type = render_product_input(matcher, all_keywords)

# Автосброс результатов при изменении названия продукции
if product_name != st.session_state.last_product_name:
    if "result" in st.session_state:
        del st.session_state.result
    if "aggregated" in st.session_state:
        del st.session_state.aggregated
    st.session_state.last_product_name = product_name

# Дополнительные параметры
params = render_additional_params()

# ============================================================
# Кнопки
# ============================================================
st.divider()

col1, col2 = st.columns([3, 1])

with col1:
    if st.button("🚀 Получить требования", type="primary", use_container_width=True):
        process_product()

with col2:
    if st.button("🔄 Сброс", use_container_width=True):
        # Очищаем только нужные ключи
        keys_to_clear = [
            "product_name_input",
            "selected_product",
            "auto_materials",
            "auto_product_type",
            "last_parsed_name",
            "last_parsed_materials",
            "result",
            "aggregated",
            "materials",
            "product_name",
            "last_product_name"
        ]
        for key in keys_to_clear:
            if key in st.session_state:
                del st.session_state[key]
        st.rerun()

# ============================================================
# Отображение результатов с выбором методов
# ============================================================
def display_results():
    """Отображает результаты экспертизы"""
    result = st.session_state.result
    aggregated = st.session_state.aggregated
    materials = st.session_state.materials

    st.divider()
    st.header("📊 Результаты экспертизы")

    st.divider()

    requirements = aggregated["requirements"]
    tabs = st.tabs(["📋 Все требования", "🧬 Биологические", "🧪 Химические", "⚙️ Механические", "📝 Примечания"])

    with tabs[0]:
        if result.requirements:
            table_data = []
            for req in result.requirements:
                # Получаем метод для показателя
                if hasattr(req, 'methods') and req.methods:
                    method_str = "; ".join(req.methods)
                else:
                    method_info = method_mapping.get(req.id, {})
                    methods_list = method_info.get("methods", [])
                    method_str = "; ".join(methods_list) if methods_list else ""

                row = {
                    "Показатель": req.name,
                    "Категория": get_category_name_ru_tests(req.category),
                    "Единица": req.unit or "—",
                    "Приложение": req.appendix or "—",
                    "Метод": method_str or "—"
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
                    # Получаем метод для показателя
                    if req.get('methods'):
                        method_str = "; ".join(req.get('methods', []))
                    else:
                        method_info = method_mapping.get(req.get("id", ""), {})
                        methods_list = method_info.get("methods", [])
                        method_str = "; ".join(methods_list) if methods_list else ""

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
                        if method_str:
                            st.caption(f"📋 Метод: {method_str}")
                        st.divider()
            else:
                st.info(f"{label} показатели не требуются")

    with tabs[4]:
        if result.notes:
            for note in list(set(result.notes)):
                st.markdown(f"- {note}")
        else:
            st.info("Примечания отсутствуют")

    # ============================================================
    # Кнопки экспорта (прямое скачивание без промежуточных кнопок)
    # ============================================================
    st.divider()
    st.subheader("📤 Экспорт результатов")

    col1, col2 = st.columns(2)

    with col1:
        # Word - прямое скачивание
        from src.services.export_service import ExportService
        word_data = ExportService.to_word(aggregated)
        st.download_button(
            label="📄 Экспорт в Word",
            data=word_data,
            file_name=ExportService._generate_filename(st.session_state.product_name, "docx"),
            mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            key="word_download",
            use_container_width=True,
            type="primary"
        )

    with col2:
        # Excel - прямое скачивание
        from src.services.export_service import ExportService
        excel_data = ExportService.to_excel(aggregated)
        st.download_button(
            label="📊 Экспорт в Excel",
            data=excel_data,
            file_name=ExportService._generate_filename(st.session_state.product_name, "xlsx"),
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            key="excel_download",
            use_container_width=True,
            type="primary"
        )

if "result" in st.session_state:
    display_results()

st.divider()
st.caption("© 2026 LightCert | Экспертная система по ТР ТС 017/2011")