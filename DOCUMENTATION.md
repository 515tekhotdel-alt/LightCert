## 📄 Полная документация проекта LightCert

```markdown
# 📚 LightCert — Экспертная система по ТР ТС 017/2011

**Версия документации:** 1.0.0  
**Дата:** 2026-08-19  
**Статус:** Актуально

---

## 📋 Оглавление

1. [Общее описание](#1-общее-описание)
2. [Быстрый старт](#2-быстрый-старт)
3. [Архитектура проекта](#3-архитектура-проекта)
4. [Структура проекта](#4-структура-проекта)
5. [База знаний (JSON)](#5-база-знаний-json)
6. [Основные компоненты](#6-основные-компоненты)
7. [Поток данных](#7-поток-данных)
8. [Схемы оценки соответствия](#8-схемы-оценки-соответствия)
9. [Добавление новых правил](#9-добавление-новых-правил)
10. [Экспорт результатов](#10-экспорт-результатов)
11. [Справочник ID показателей](#11-справочник-id-показателей)
12. [Часто задаваемые вопросы](#12-часто-задаваемые-вопросы)
13. [Устранение неполадок](#13-устранение-неполадок)

---

## 1. Общее описание

### 1.1 Назначение

**LightCert** — это экспертная система для автоматического подбора обязательных показателей испытаний продукции легкой промышленности в соответствии с требованиями **ТР ТС 017/2011** «О безопасности продукции легкой промышленности».

### 1.2 Целевая аудитория

- **Специалисты по сертификации** — для быстрого определения перечня испытаний
- **Эксперты испытательных лабораторий** — для формирования протоколов
- **Производители** — для проверки требований к своей продукции

### 1.3 Основные возможности

| Функция | Описание |
|---|---|
| **Автоопределение продукции** | По названию определяет группу, слой и материалы |
| **Подбор показателей** | На основе правил из ТР ТС 017/2011 |
| **Динамические методы** | Для «Состава сырья» методы подбираются по составу и типу изделия |
| **Гибридный детект типа** | Автоопределение + ручная корректировка (трикотаж/швейное) |
| **Экспорт** | Word (таблица) и Excel (2 листа: информация + требования) |
| **Короткие имена файлов** | Автоматическая генерация от 3 первых слов + дата+время |

### 1.4 Технологический стек

| Компонент | Технология | Версия |
|---|---|---|
| **Язык** | Python | 3.10+ |
| **Интерфейс** | Streamlit | 1.28+ |
| **Морфологический анализ** | pymorphy3 | 3.0+ |
| **Работа с Excel** | openpyxl | 3.1+ |
| **Работа с Word** | python-docx | 1.1+ |
| **Валидация данных** | Pydantic | 2.0+ |
| **Логирование** | loguru | 0.7+ |
| **Контроль версий** | Git + GitHub | — |

---

## 2. Быстрый старт

### 2.1 Клонирование репозитория

```bash
git clone https://github.com/515tekhotdel-alt/LightCert.git
cd LightCert
```

### 2.2 Создание виртуального окружения

**Windows:**
```bash
python -m venv .venv
.venv\Scripts\activate
```

**macOS / Linux:**
```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 2.3 Установка зависимостей

```bash
pip install -r requirements.txt
```

### 2.4 Запуск приложения

```bash
streamlit run app.py
```

Приложение откроется в браузере по адресу: `http://localhost:8501`

### 2.5 Первая проверка

1. Введите в поле «Наименование и состав продукции»:  
   `Свитер шерстяной, 100% шерсть`
2. Выберите **Слой: 1**
3. Нажмите **«🚀 Получить требования»**
4. Проверьте результат — должны появиться показатели с методами

---

## 3. Архитектура проекта

### 3.1 Общая схема

```
┌─────────────────────────────────────────────────────────────────────────┐
│                         ПОЛЬЗОВАТЕЛЬСКИЙ ИНТЕРФЕЙС                      │
│                              (Streamlit)                                │
│                                                                         │
│  ┌─────────────────────────────────────────────────────────────────┐   │
│  │                         app.py                                   │   │
│  │  - Ввод данных (название, группа, слой, материалы, параметры)   │   │
│  │  - Кнопка «Получить требования»                                 │   │
│  │  - Отображение результатов (таблица с методами)                 │   │
│  │  - Кнопки экспорта (Word / Excel)                               │   │
│  └─────────────────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                         БИЗНЕС-ЛОГИКА                                  │
│                                                                         │
│  ┌─────────────────────────────────────────────────────────────────┐   │
│  │                   src/engine/rules_engine.py                     │   │
│  │                        (Главный движок)                          │   │
│  │                                                                   │   │
│  │  ┌─────────────┐  ┌─────────────┐  ┌─────────────────────────┐ │   │
│  │  │ Определение │  │ Определение │  │   Подбор показателей    │ │   │
│  │  │   группы    │→│    слоя     │→│    и методов             │ │   │
│  │  └─────────────┘  └─────────────┘  └─────────────────────────┘ │   │
│  └─────────────────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                         СЛОЙ ДАННЫХ                                    │
│                                                                         │
│  ┌─────────────────────────────────────────────────────────────────┐   │
│  │                   src/data/loader.py                             │   │
│  │                  (Загрузка JSON-файлов)                          │   │
│  └─────────────────────────────────────────────────────────────────┘   │
│                                    │                                   │
│  ┌─────────────────────────────────────────────────────────────────┐   │
│  │              src/data/knowledge_base/                            │   │
│  │                  (JSON-файлы базы знаний)                       │   │
│  └─────────────────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                        СЕРВИСЫ                                         │
│                                                                         │
│  ┌─────────────────────────────────────────────────────────────────┐   │
│  │              src/services/export_service.py                      │   │
│  │              (Экспорт в Word и Excel)                           │   │
│  └─────────────────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────────────────┘
```

### 3.2 Модули и их ответственность

| Модуль | Файл | Ответственность |
|---|---|---|
| **Интерфейс** | `app.py` | Точка входа, UI, обработка событий |
| **Движок правил** | `src/engine/rules_engine.py` | Главная логика подбора показателей |
| **Агрегатор** | `src/engine/aggregator.py` | Группировка и форматирование результатов |
| **Определение категории** | `src/engine/category_detector.py` | Автоопределение группы и слоя по названию |
| **Парсер состава** | `src/engine/composition_parser.py` | Извлечение материалов из названия |
| **Обработчик слоёв** | `src/engine/layer_handler.py` | Правила для слоёв одежды |
| **Обработчик материалов** | `src/engine/material_handler.py` | Химические показатели по материалам |
| **Обработчик исключений** | `src/engine/exception_handler.py` | Исключения из общих правил |
| **Сопоставитель продуктов** | `src/engine/product_matcher.py` | Маппинг названий к категориям |
| **Загрузчик данных** | `src/data/loader.py` | Загрузка JSON-файлов |
| **Модели данных** | `src/data/models.py` | Pydantic-модели |
| **Экспорт** | `src/services/export_service.py` | Генерация Word и Excel |
| **UI-компоненты** | `src/ui/ui_components.py` | Переиспользуемые элементы UI |
| **Переводы** | `src/ui/translations.py` | Справочники переводов |

---

## 4. Структура проекта

### 4.1 Полная структура

```
LightCert/
├── app.py                         # Главный файл Streamlit
├── requirements.txt               # Зависимости Python
├── pyproject.toml                 # Конфигурация проекта
├── .env                           # Переменные окружения
├── .gitignore                     # Игнорируемые файлы Git
│
├── data/                          # Данные
│   └── exports/                   # Экспортированные файлы (создаётся автоматически)
│
├── src/                           # Исходный код
│   ├── __init__.py
│   │
│   ├── data/                      # Слой данных
│   │   ├── __init__.py
│   │   ├── loader.py              # Загрузчик JSON
│   │   ├── models.py              # Pydantic-модели
│   │   │
│   │   └── knowledge_base/        # База знаний (JSON)
│   │       ├── appendix_4_rules.json
│   │       ├── classification.json
│   │       ├── exceptions.json
│   │       ├── layer_rules.json
│   │       ├── material_keywords.json
│   │       ├── material_rules.json
│   │       ├── method_mapping.json
│   │       ├── test_reference.json
│   │       └── test_rules.json
│   │
│   ├── engine/                    # Движки
│   │   ├── __init__.py
│   │   ├── aggregator.py          # Агрегатор результатов
│   │   ├── category_detector.py   # Детектор категории (с pymorphy3)
│   │   ├── composition_parser.py  # Парсер состава
│   │   ├── exception_handler.py   # Обработчик исключений
│   │   ├── layer_handler.py       # Обработчик слоёв
│   │   ├── material_handler.py    # Обработчик материалов
│   │   ├── product_matcher.py     # Сопоставитель продуктов
│   │   ├── rules_engine.py        # ГЛАВНЫЙ ДВИЖОК
│   │   └── validators.py          # Валидаторы
│   │
│   ├── services/                  # Сервисы
│   │   ├── __init__.py
│   │   └── export_service.py      # Экспорт в Word/Excel
│   │
│   └── ui/                        # UI компоненты
│       ├── __init__.py
│       ├── translations.py        # Справочники переводов
│       └── ui_components.py       # UI-компоненты
│
├── tests/                         # Тесты
│   ├── __init__.py
│   └── conftest.py
│
└── docs/                          # Документация (опционально)
    └── README.md
```

### 4.2 Файлы, которые можно удалять без вреда

| Папка/Файл | Причина |
|---|---|
| `scripts/` | Все скрипты — временные/отладочные |
| `src/core/` | Не используется |
| `src/utils/` | Не используется |
| `src/ui/components/` | Не используется (есть `ui_components.py`) |
| `src/ui/pages/` | Не используется |
| `src/services/product_processor.py` | Не используется |
| `src/services/result_builder.py` | Не используется |
| `data/exports/*.xlsx`, `*.docx` | Временные файлы |
| `src/data/knowledge_base/product_groups.json` | Не используется |
| `src/data/knowledge_base/product_mapping.json` | Не используется |

---

## 5. База знаний (JSON)

### 5.1 Описание файлов

| Файл | Назначение | Ключевые поля |
|---|---|---|
| `classification.json` | Классификаторы (группы, слои, материалы) | `product_groups`, `layers`, `material_types` |
| `test_rules.json` | Правила подбора показателей | `rules` → `condition` + `result` |
| `test_reference.json` | Справочник показателей | `tests` → описание показателя |
| `layer_rules.json` | Правила по слоям | `rules` → `1`, `2`, `3` |
| `material_rules.json` | Химические показатели по материалам | `materials` → `appendix_3` |
| `exceptions.json` | Исключения из правил | `exceptions` → `condition` + `excluded_tests` |
| `method_mapping.json` | Сопоставление ID с методами | `mapping` → `ID` → `methods` |
| `material_keywords.json` | Ключевые слова для материалов | `materials` → `keywords` |
| `appendix_4_rules.json` | Летучие вещества | `substances` → `name`, `norm` |

### 5.2 Структура `test_rules.json`

```json
{
  "version": "1.0.0",
  "description": "...",
  "last_updated": "2026-08-04",
  "rules": [
    {
      "id": "rule_001",
      "condition": {
        "group": "textile",      // textile | footwear | leather_fur | carpets
        "layer": 1,              // 1 | 2 | 3
        "type": null,            // sport | swimwear | hosiery | corsetry | ...
        "material": null         // ["natural", "polyester", ...]
      },
      "result": {
        "tests": [
          "hygroscopicity",
          "air_permeability",
          ...
        ],
        "environment": "water",   // water | air
        "certification_type": "certification"  // certification | declaration
      },
      "description": "Текстиль и одежда 1-го слоя (сертификация)"
    }
  ]
}
```

### 5.3 Структура `test_reference.json`

```json
{
  "version": "1.0.0",
  "description": "...",
  "last_updated": "2026-08-09",
  "tests": {
    "hygroscopicity": {
      "name": "Гигроскопичность",
      "unit": "%",
      "appendix": "2",
      "description": "Способность материала поглощать влагу из окружающей среды",
      "norm_for_layer": {
        "1": {"value": 6, "operator": "not_less"},
        "2": {"value": "not_determined", "operator": "none"},
        "3": {"value": "not_determined", "operator": "none"}
      }
    }
  }
}
```

### 5.4 Структура `method_mapping.json`

```json
{
  "version": "1.0.0",
  "description": "...",
  "last_updated": "2026-08-18",
  "mapping": {
    "hygroscopicity": {
      "program_name": "hygroscopicity",
      "table_names": ["Гигроскопичность"],
      "methods": ["ГОСТ 3816-81, п.3"],
      "environment": null
    },
    "chemical_water_acetaldehyde": {
      "program_name": "chemical_water_acetaldehyde",
      "table_names": ["Ацетальдегид"],
      "methods": ["МУК 4.1.3166-14"],
      "environment": "water"
    }
  }
}
```

### 5.5 Структура `material_rules.json`

```json
{
  "version": "1.0.0",
  "description": "...",
  "last_updated": "2026-08-17",
  "materials": {
    "polyester": {
      "name": "Полиэфирные",
      "appendix_3": {
        "substances": [
          {"name": "Диметилтерефталат", "water": 1.5, "air": 0.01},
          {"name": "Ацетальдегид", "water": 0.2, "air": 0.01},
          {"name": "Толуол", "water": 0.5, "air": 0.6}
        ]
      }
    }
  }
}
```

### 5.6 Структура `exceptions.json`

```json
{
  "version": "1.0.0",
  "description": "...",
  "last_updated": "2026-08-04",
  "exceptions": [
    {
      "id": "exc_001",
      "condition": {
        "group": "textile",
        "layer": 1,
        "type": "sport"
      },
      "excluded_tests": ["hygroscopicity"],
      "reason": "Спортивное назначение (п. 1 Примечаний к Приложению 2)",
      "note": "При этом обязательно указание спортивного назначения на маркировке изделий"
    }
  ]
}
```

---

## 6. Основные компоненты

### 6.1 `rules_engine.py` — Главный движок

**Основные методы:**

| Метод | Назначение |
|---|---|
| `process(product_data)` | Главный метод — обрабатывает входные данные и возвращает `TestResult` |
| `_build_requirements()` | Собирает требования для продукции |
| `_determine_product_type()` | Определяет тип изделия (трикотаж/швейное) по названию |
| `_get_composition_methods()` | Подбирает методы для состава сырья |
| `_get_test_id_for_substance()` | Генерирует ID для химических веществ |

**Пример использования:**

```python
from src.engine.rules_engine import RulesEngine
from src.data.loader import KnowledgeBaseLoader

loader = KnowledgeBaseLoader()
engine = RulesEngine(loader)

product_data = {
    "name": "Свитер шерстяной, 100% шерсть",
    "material": "natural",
    "group": "textile",
    "layer": 1
}

result = engine.process(product_data)
```

### 6.2 `category_detector.py` — Детектор категории

**Особенности:**
- Использует `pymorphy3` для лемматизации (приведение слов к нормальной форме)
- Ищет ключевые слова в названии
- Возвращает категорию, группу и слой

**Пример работы:**

```python
detector = CategoryDetector()
result = detector.detect_category("Свитер шерстяной")
# result = ("легкое_платье", ProductGroup.TEXTILE, Layer.SECOND)
```

### 6.3 `composition_parser.py` — Парсер состава

**Особенности:**
- Ищет ключевые слова **во всём тексте** (не только в составе с процентами)
- При наличии процентов определяет **основной материал** (с наибольшим процентом)

**Пример работы:**

```python
parser = CompositionParser()
name, materials = parser.extract_and_parse("Свитер, 80% шерсть, 20% полиамид")
# name = "Свитер"
# materials = ["natural", "polyamide"]  # natural — основной
```

### 6.4 `aggregator.py` — Агрегатор результатов

**Основные методы:**

| Метод | Назначение |
|---|---|
| `aggregate(result)` | Группирует требования по категориям |
| `to_markdown(result)` | Преобразует в Markdown |
| `to_dataframe(result)` | Преобразует в pandas DataFrame |

---

## 7. Поток данных

### 7.1 Схема обработки

```
1. ПОЛЬЗОВАТЕЛЬСКИЙ ВВОД
   ├── Наименование продукции
   ├── Группа (auto/ручной)
   ├── Слой (auto/ручной)
   ├── Материалы (auto/ручной)
   ├── Тип изделия (auto/ручной: трикотаж/швейное)
   └── Дополнительные параметры (спортивное, столовое белье, и т.д.)
   
2. ВАЛИДАЦИЯ (validators.py)
   └── Проверка обязательных полей
   
3. ОПРЕДЕЛЕНИЕ ГРУППЫ И СЛОЯ (category_detector.py)
   └── Поиск ключевых слов в названии
   
4. ОПРЕДЕЛЕНИЕ МАТЕРИАЛОВ (composition_parser.py)
   └── Поиск ключевых слов в названии
   
5. ОПРЕДЕЛЕНИЕ ТИПА ИЗДЕЛИЯ (rules_engine.py)
   └── Трикотажное / Швейное (авто или ручной выбор)
   
6. ПОДБОР ПОКАЗАТЕЛЕЙ (rules_engine.py)
   ├── Загрузка правил из test_rules.json
   ├── Применение правил по условиям
   ├── Разворачивание химических показателей
   └── Добавление формальдегида
   
7. ПРИМЕНЕНИЕ ИСКЛЮЧЕНИЙ (exception_handler.py)
   └── Удаление исключенных показателей
   
8. АГРЕГАЦИЯ РЕЗУЛЬТАТОВ (aggregator.py)
   └── Группировка по категориям
   
9. ОТОБРАЖЕНИЕ (app.py)
   ├── Таблица с показателями и методами
   └── Кнопки экспорта
   
10. ЭКСПОРТ (export_service.py)
    ├── Word (таблица)
    └── Excel (2 листа)
```

### 7.2 Структура результата

```python
TestResult(
    product_name="Свитер шерстяной",
    group=ProductGroup.TEXTILE,
    layer=Layer.SECOND,
    material=MaterialType.NATURAL,
    certification_type=CertificationType.CERTIFICATION,
    test_environment=TestEnvironment.WATER,
    requirements=[
        TestRequirement(
            id="hygroscopicity",
            name="Гигроскопичность",
            unit="%",
            appendix="2",
            environment=None,
            category="biological",
            methods=[]  # или ["ГОСТ 3816-81, п.3"]
        ),
        # ...
    ],
    exceptions_applied=[],
    notes=["Непосредственный контакт с кожей человека"]
)
```

---

## 8. Схемы оценки соответствия

### 8.1 Формы оценки

| Форма | Описание | Код |
|---|---|---|
| **Сертификация** | Обязательная сертификация | `certification` |
| **Декларирование** | Декларирование соответствия | `declaration` |
| **Зависит от продукта** | Определяется по продукту | `depends_on_product` |

### 8.2 Связь со слоями

| Слой | Форма оценки | Среда испытаний |
|---|---|---|
| 1-й слой | Сертификация | Водная |
| 2-й слой | Декларирование | Водная |
| 3-й слой | Декларирование | Воздушная |

---

## 9. Добавление новых правил

### 9.1 Добавление нового показателя

1. **Добавить в `test_reference.json`**:

```json
"new_test": {
  "name": "Новый показатель",
  "unit": "ед.",
  "appendix": "2",
  "description": "Описание показателя"
}
```

2. **Добавить в `test_rules.json`** в нужное правило:

```json
"tests": [
  "existing_test",
  "new_test"
]
```

3. **Добавить метод в `method_mapping.json`**:

```json
"new_test": {
  "program_name": "new_test",
  "table_names": ["Новый показатель"],
  "methods": ["ГОСТ 12345-67"],
  "environment": null
}
```

### 9.2 Добавление нового материала

1. **Добавить в `classification.json`**:

```json
"new_material": {
  "name": "Новый материал",
  "examples": ["пример1", "пример2"]
}
```

2. **Добавить ключевые слова в `material_keywords.json`**:

```json
"new_material": {
  "name": "Новый материал",
  "keywords": ["ключевое", "слово", "keyword"]
}
```

3. **Добавить химические показатели в `material_rules.json`**:

```json
"new_material": {
  "name": "Новый материал",
  "appendix_3": {
    "substances": [
      {"name": "Вещество", "water": 1.0, "air": 0.1}
    ]
  }
}
```

### 9.3 Добавление нового исключения

1. **Добавить в `exceptions.json`**:

```json
{
  "id": "exc_013",
  "condition": {
    "group": "textile",
    "layer": 1,
    "type": "new_type"
  },
  "excluded_tests": ["test_to_exclude"],
  "reason": "Причина исключения",
  "note": "Примечание"
}
```

---

## 10. Экспорт результатов

### 10.1 Экспорт в Word

**Особенности:**
- Таблица с колонками: №, Показатель, Единица, Норматив, Метод
- Автоподбор ширины колонок
- Имя файла: `{первые_3_слова}_{дата-время}.docx`

**Пример:** `Свитер_шерстяной_шерстяной_2026-08-19_15-30.docx`

### 10.2 Экспорт в Excel

**Особенности:**
- Лист 1: Основная информация (продукция, группа, слой, форма оценки, среда)
- Лист 2: Требования (категория, показатель, единица, норматив, среда, метод)
- Без вкладки «Примечания»

**Имя файла:** `{первые_3_слова}_{дата-время}.xlsx`

---

## 11. Справочник ID показателей

### 11.1 Биологические показатели

| ID | Название | Приложение |
|---|---|---|
| `hygroscopicity` | Гигроскопичность | 2 |
| `air_permeability` | Воздухопроницаемость | 2 |
| `electrostatic_field` | Напряженность электростатического поля | 2 |
| `odor_intensity` | Интенсивность запаха | ст.4 п.3 |
| `water_absorption` | Водопоглощение | 2 |
| `capillarity` | Капиллярность | 2 |

### 11.2 Химические показатели

| ID | Название | Приложение | Среда |
|---|---|---|---|
| `formaldehyde_75` | Свободный формальдегид (75 мкг/г) | 2 | — |
| `formaldehyde_300` | Свободный формальдегид (300 мкг/г) | 2 | — |
| `chemical_water_environment` | Химические показатели (вода) | 3 | Водная |
| `chemical_air_environment` | Химические показатели (воздух) | 3 | Воздушная |
| `volatile_substances` | Летучие вещества | 4 | Воздушная |
| `toxicity_index_water` | Индекс токсичности (вода) | ст.4 п.2 | — |
| `toxicity_index_air` | Индекс токсичности (воздух) | ст.4 п.2 | — |

### 11.3 Цветоустойчивость

| ID | Название | Приложение |
|---|---|---|
| `color_fastness_sweat` | Устойчивость окраски к поту | 2, 6, 8 |
| `color_fastness_water` | Устойчивость окраски к дистиллированной воде | 2 |
| `color_fastness_washing` | Устойчивость окраски к стирке | 2 |
| `color_fastness_dry` | Устойчивость окраски к сухому трению | 2, 6, 8 |
| `color_fastness_wet` | Устойчивость окраски к мокрому трению | 6, 8 |
| `color_fastness_sea_water` | Устойчивость окраски к морской воде | 2 |

### 11.4 Химические вещества (конкретные)

| ID | Вещество | Приложение | Среда |
|---|---|---|---|
| `chemical_water_acetaldehyde` | Ацетальдегид | 3 | Водная |
| `chemical_water_benzene` | Бензол | 3 | Водная |
| `chemical_water_toluene` | Толуол | 3 | Водная |
| `chemical_water_dimethylterephthalate` | Диметилтерефталат | 3 | Водная |
| `chemical_water_caprolactam` | Капролактам | 3 | Водная |
| `chemical_water_ethylene_glycol` | Этиленгликоль | 3 | Водная |
| `heavy_metals_cobalt` | Кобальт | 3 | Водная |
| `heavy_metals_copper` | Медь | 3 | Водная |
| `heavy_metals_arsenic` | Мышьяк | 3 | Водная |
| `heavy_metals_nickel` | Никель | 3 | Водная |
| `heavy_metals_chromium` | Хром | 3 | Водная |
| `heavy_metals_lead` | Свинец | 3 | Водная |

### 11.5 Летучие вещества (Приложение 4)

| ID | Вещество |
|---|---|
| `volatile_air_methyl_acrylate` | Метилакрилат |
| `volatile_air_methyl_methacrylate` | Метилметакрилат |
| `volatile_air_styrene` | Стирол |
| `volatile_air_xylenes` | Ксилолы |
| `volatile_air_vinyl_acetate` | Винилацетат |
| `volatile_air_methyl_alcohol` | Спирт метиловый |
| `volatile_air_butyl_alcohol` | Спирт бутиловый |
| `volatile_air_phenol` | Фенол |
| `volatile_air_acetaldehyde` | Ацетальдегид |
| `volatile_air_toluene` | Толуол |

### 11.6 Прочие

| ID | Название | Приложение |
|---|---|---|
| `composition_check` | Состав сырья | ст.11 п.2 |
| `sole_attachment_strength` | Прочность крепления подошвы | 5 |
| `heel_attachment_strength` | Прочность крепления каблука | 5 |
| `sole_bending_resistance` | Стойкость подошвы к изгибу | 5 |
| `sole_impact_strength` | Ударная прочность подошвы | 5 |
| `footwear_flexibility` | Гибкость обуви | 5 |
| `waterproof` | Водонепроницаемость | 5 |
| `chromium_vi` | Массовая доля хрома (VI) | 8 |
| `free_sulfuric_acid` | Свободная серная кислота | 6, 8 |
| `fur_ph` | pH водной вытяжки меха | 8 |
| `fur_heat_resistance` | Температура сваривания меха | 8 |

---

## 12. Часто задаваемые вопросы

### 12.1 Почему не определяется тип изделия (трикотаж/швейное)?

**Причина:** В названии нет ключевых слов из списков `knit_keywords` или `woven_keywords`.

**Решение:** Добавьте недостающие ключевые слова в `rules_engine.py` в методы `_determine_product_type()` или выберите тип вручную в интерфейсе.

### 12.2 Почему для «Состава сырья» выводятся все методы?

**Причина:** В `method_mapping.json` для `composition_check` указаны все методы.

**Решение:** Программа подбирает методы динамически в `_get_composition_methods()`. Убедитесь, что в `method_mapping.json` для `composition_check` поле `methods` пустое, а `"dynamic": true`.

### 12.3 Как добавить новый метод для показателя?

1. Откройте `method_mapping.json`
2. Найдите нужный ID
3. Добавьте метод в массив `methods`

```json
"hygroscopicity": {
  "program_name": "hygroscopicity",
  "table_names": ["Гигроскопичность"],
  "methods": ["ГОСТ 3816-81, п.3", "НОВЫЙ ГОСТ 12345-67"],
  "environment": null
}
```

### 12.4 Почему программа не определяет материал?

**Причина:** Ключевое слово отсутствует в `material_keywords.json`.

**Решение:** Добавьте ключевое слово в соответствующий материал.

```json
"natural": {
  "name": "Натуральные (хлопок, лен, шерсть)",
  "keywords": [
    "хлопок",
    "новое_слово",  // ← добавить
    ...
  ]
}
```

### 12.5 Как изменить имя экспортируемого файла?

В `export_service.py` есть метод `_generate_filename()`. Измените логику формирования имени.

---

## 13. Устранение неполадок

### 13.1 Ошибка: `ModuleNotFoundError: No module named 'src.services.product_processor'`

**Причина:** Файл удалён, но остался импорт в `__init__.py`.

**Решение:** Отредактируйте `src/services/__init__.py`:

```python
from .export_service import ExportService
__all__ = ["ExportService"]
```

### 13.2 Ошибка: `streamlit.errors.StreamlitAPIException: st.session_state.product_name_input cannot be modified`

**Причина:** Попытка изменить значение виджета после его создания.

**Решение:** В кнопке «Сброс» используйте `st.rerun()` без изменения `product_name_input`.

### 13.3 Кэш Streamlit не обновляется

```bash
streamlit cache clear
```

### 13.4 Ошибка при импорте `pymorphy3`

```bash
pip install pymorphy3
```

---

## 14. Контакты и поддержка

### 14.1 Репозиторий

**GitHub:** https://github.com/515tekhotdel-alt/LightCert

### 14.2 Ветки

| Ветка | Назначение |
|---|---|
| `main` | Стабильная версия |
| `feature/*` | Новые функциональности |
| `fix/*` | Исправления ошибок |

### 14.3 Создание новой ветки

```bash
git checkout -b feature/новая-функциональность
```

---

## 15. Приложение: Структура JSON-файлов

### 15.1 `test_rules.json` — полный пример

```json
{
  "version": "1.0.0",
  "description": "Правила подбора показателей",
  "last_updated": "2026-08-04",
  "rules": [
    {
      "id": "rule_001",
      "condition": {
        "group": "textile",
        "layer": 1
      },
      "result": {
        "tests": [
          "hygroscopicity",
          "air_permeability",
          "electrostatic_field",
          "formaldehyde_75",
          "chemical_water_environment",
          "volatile_substances",
          "toxicity_index_water",
          "toxicity_index_air",
          "odor_intensity",
          "color_fastness_sweat",
          "color_fastness_washing",
          "color_fastness_dry",
          "composition_check"
        ],
        "environment": "water",
        "certification_type": "certification"
      },
      "description": "Текстиль и одежда 1-го слоя"
    }
  ]
}
```

### 15.2 `method_mapping.json` — полный пример

```json
{
  "version": "1.0.0",
  "description": "Сопоставление ID показателей с методами",
  "last_updated": "2026-08-18",
  "mapping": {
    "hygroscopicity": {
      "program_name": "hygroscopicity",
      "table_names": ["Гигроскопичность"],
      "methods": ["ГОСТ 3816-81, п.3"],
      "environment": null
    },
    "composition_check": {
      "program_name": "composition_check",
      "table_names": ["Состав сырья"],
      "methods": [],
      "environment": null,
      "dynamic": true
    }
  }
}
```

---

## 📝 История изменений

| Дата | Версия | Изменения |
|---|---|---|
| 2026-08-19 | 1.0.0 | Первая полная версия документации |
| 2026-08-18 | 0.9.0 | Добавлен гибридный детект типа изделия |
| 2026-08-17 | 0.8.0 | Исправлены методы для химических показателей |
| 2026-08-16 | 0.7.0 | Добавлен экспорт в Word с таблицей |

---

**© 2026 LightCert | Экспертная система по ТР ТС 017/2011**
```


