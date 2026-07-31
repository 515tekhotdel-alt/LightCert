"""
Компонент автоподсказок для Streamlit
"""

import streamlit as st
import json
from typing import List, Callable, Optional, Any
from streamlit.components.v1 import html


def autocomplete_input(
        label: str,
        options: List[str],
        value: str = "",
        placeholder: str = "Начните вводить...",
        key: Optional[str] = None,
        on_select: Optional[Callable] = None,
        max_suggestions: int = 10
) -> str:
    """
    Компонент ввода с автоподсказками

    Args:
        label: Подпись поля
        options: Список вариантов для автоподсказок
        value: Начальное значение
        placeholder: Плейсхолдер
        key: Уникальный ключ для компонента
        on_select: Функция, вызываемая при выборе варианта
        max_suggestions: Максимальное количество подсказок

    Returns:
        str: Выбранное значение
    """

    # Преобразуем options в JSON для передачи в JS
    options_json = json.dumps(options)

    # HTML-код компонента с автоподсказками
    component_html = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="UTF-8">
        <style>
            .autocomplete-container {{
                position: relative;
                width: 100%;
                font-family: -apple-system, BlinkMacSystemFont, sans-serif;
            }}

            .autocomplete-input {{
                width: 100%;
                padding: 10px 12px;
                border: 1px solid #ccc;
                border-radius: 6px;
                font-size: 14px;
                box-sizing: border-box;
                transition: border-color 0.2s;
            }}

            .autocomplete-input:focus {{
                outline: none;
                border-color: #4CAF50;
                box-shadow: 0 0 0 2px rgba(76, 175, 80, 0.2);
            }}

            .autocomplete-input:disabled {{
                background: #f5f5f5;
                cursor: not-allowed;
            }}

            .autocomplete-suggestions {{
                position: absolute;
                top: 100%;
                left: 0;
                right: 0;
                background: white;
                border: 1px solid #ccc;
                border-top: none;
                border-radius: 0 0 6px 6px;
                max-height: 200px;
                overflow-y: auto;
                z-index: 1000;
                box-shadow: 0 4px 8px rgba(0,0,0,0.1);
                display: none;
            }}

            .autocomplete-suggestions.show {{
                display: block;
            }}

            .autocomplete-suggestion {{
                padding: 8px 12px;
                cursor: pointer;
                transition: background 0.2s;
                font-size: 14px;
                border-bottom: 1px solid #f0f0f0;
            }}

            .autocomplete-suggestion:last-child {{
                border-bottom: none;
            }}

            .autocomplete-suggestion:hover {{
                background: #f0f7ff;
            }}

            .autocomplete-suggestion.active {{
                background: #e3f0ff;
            }}

            .autocomplete-suggestion .highlight {{
                font-weight: bold;
                color: #1a73e8;
            }}

            .autocomplete-suggestion .category {{
                color: #888;
                font-size: 12px;
                float: right;
            }}

            .autocomplete-no-suggestions {{
                padding: 12px;
                color: #888;
                font-style: italic;
                text-align: center;
            }}

            .autocomplete-selected {{
                display: none;
            }}
        </style>
    </head>
    <body>
        <div class="autocomplete-container">
            <input 
                type="text" 
                class="autocomplete-input" 
                id="autocomplete-input"
                placeholder="{placeholder}"
                value="{value}"
                autocomplete="off"
            />
            <div class="autocomplete-suggestions" id="autocomplete-suggestions"></div>
            <input type="hidden" id="selected-value" value="{value}" />
        </div>

        <script>
            // Данные для автоподсказок
            const options = {options_json};
            const maxSuggestions = {max_suggestions};

            const input = document.getElementById('autocomplete-input');
            const suggestionsContainer = document.getElementById('autocomplete-suggestions');
            const selectedValue = document.getElementById('selected-value');

            let currentSuggestions = [];
            let activeIndex = -1;
            let isSelecting = false;

            // Фильтрация и поиск с учетом релевантности
            function getSuggestions(query) {{
                if (!query || query.length < 2) return [];

                const normalizedQuery = query.toLowerCase().trim();
                const results = [];

                for (const option of options) {{
                    const normalizedOption = option.toLowerCase();
                    // Проверяем вхождение подстроки
                    if (normalizedOption.includes(normalizedQuery)) {{
                        // Вычисляем релевантность (чем короче и точнее совпадение, тем выше)
                        const index = normalizedOption.indexOf(normalizedQuery);
                        const relevance = 1 / (index + 1) + (1 / (normalizedOption.length - normalizedQuery.length + 1));
                        results.push({{
                            text: option,
                            relevance: relevance,
                            matchIndex: index,
                            matchLength: normalizedQuery.length
                        }});
                    }}
                }}

                // Сортируем по релевантности
                results.sort((a, b) => b.relevance - a.relevance);

                // Возвращаем уникальные результаты
                const uniqueResults = [];
                const seen = new Set();
                for (const result of results) {{
                    if (!seen.has(result.text)) {{
                        seen.add(result.text);
                        uniqueResults.push(result);
                    }}
                }}

                return uniqueResults.slice(0, maxSuggestions);
            }}

            // Отображение подсказок
            function renderSuggestions(suggestions, query) {{
                if (!suggestions.length) {{
                    suggestionsContainer.innerHTML = '<div class="autocomplete-no-suggestions">Нет совпадений</div>';
                    suggestionsContainer.classList.add('show');
                    return;
                }}

                const normalizedQuery = query.toLowerCase().trim();
                let html = '';

                for (let i = 0; i < suggestions.length; i++) {{
                    const s = suggestions[i];
                    const text = s.text;
                    const index = text.toLowerCase().indexOf(normalizedQuery);

                    let highlighted = text;
                    if (index !== -1) {{
                        const before = text.substring(0, index);
                        const match = text.substring(index, index + normalizedQuery.length);
                        const after = text.substring(index + normalizedQuery.length);
                        highlighted = before + '<span class="highlight">' + match + '</span>' + after;
                    }}

                    const activeClass = i === activeIndex ? 'active' : '';
                    html += `<div class="autocomplete-suggestion {activeClass}" data-index="${{i}}">${{highlighted}}</div>`;
                }}

                suggestionsContainer.innerHTML = html;
                suggestionsContainer.classList.add('show');

                // Добавляем обработчики кликов
                document.querySelectorAll('.autocomplete-suggestion').forEach(el => {{
                    el.addEventListener('click', function() {{
                        const index = parseInt(this.dataset.index);
                        selectSuggestion(index);
                    }});
                }});
            }}

            // Выбор подсказки
            function selectSuggestion(index) {{
                if (index < 0 || index >= currentSuggestions.length) return;

                const suggestion = currentSuggestions[index];
                input.value = suggestion.text;
                selectedValue.value = suggestion.text;
                suggestionsContainer.classList.remove('show');
                activeIndex = -1;
                isSelecting = true;

                // Отправляем событие в Streamlit
                const event = new CustomEvent('streamlit:autocomplete', {{
                    detail: {{
                        value: suggestion.text,
                        selected: true
                    }}
                }});
                window.dispatchEvent(event);

                setTimeout(() => {{
                    isSelecting = false;
                }}, 100);
            }}

            // Обработчики событий
            input.addEventListener('input', function() {{
                if (isSelecting) return;

                const query = this.value;
                const suggestions = getSuggestions(query);
                currentSuggestions = suggestions;
                activeIndex = -1;

                if (suggestions.length > 0) {{
                    renderSuggestions(suggestions, query);
                }} else {{
                    suggestionsContainer.classList.remove('show');
                }}

                // Отправляем событие в Streamlit
                const event = new CustomEvent('streamlit:autocomplete', {{
                    detail: {{
                        value: query,
                        suggestions: suggestions.map(s => s.text)
                    }}
                }});
                window.dispatchEvent(event);
            }});

            input.addEventListener('keydown', function(e) {{
                if (!suggestionsContainer.classList.contains('show')) return;

                const suggestions = document.querySelectorAll('.autocomplete-suggestion');

                if (e.key === 'ArrowDown') {{
                    e.preventDefault();
                    activeIndex = Math.min(activeIndex + 1, suggestions.length - 1);
                    renderSuggestions(currentSuggestions, input.value);
                }} else if (e.key === 'ArrowUp') {{
                    e.preventDefault();
                    activeIndex = Math.max(activeIndex - 1, -1);
                    renderSuggestions(currentSuggestions, input.value);
                }} else if (e.key === 'Enter' && activeIndex >= 0) {{
                    e.preventDefault();
                    selectSuggestion(activeIndex);
                }} else if (e.key === 'Escape') {{
                    suggestionsContainer.classList.remove('show');
                    activeIndex = -1;
                }}
            }});

            input.addEventListener('blur', function() {{
                setTimeout(() => {{
                    suggestionsContainer.classList.remove('show');
                }}, 200);
            }});

            input.addEventListener('focus', function() {{
                if (this.value.length >= 2) {{
                    const suggestions = getSuggestions(this.value);
                    if (suggestions.length > 0) {{
                        currentSuggestions = suggestions;
                        renderSuggestions(suggestions, this.value);
                    }}
                }}
            }});

            // Инициализация
            if (input.value.length >= 2) {{
                const suggestions = getSuggestions(input.value);
                if (suggestions.length > 0) {{
                    currentSuggestions = suggestions;
                    renderSuggestions(suggestions, input.value);
                }}
            }}

            // Функция для получения выбранного значения
            window.getAutocompleteValue = function() {{
                return selectedValue.value;
            }};
        </script>
    </body>
    </html>
    """

    # Отображаем компонент
    with st.container():
        st.markdown(f"**{label}**")
        html(component_html, height=250, scrolling=False)

        # Возвращаем значение через session state
        if key:
            # Используем session state для хранения значения
            if f"autocomplete_{key}" not in st.session_state:
                st.session_state[f"autocomplete_{key}"] = value

            # Получаем значение из hidden input через JS (упрощенно)
            # В реальности нужно использовать Streamlit компоненты для передачи данных
            return st.session_state.get(f"autocomplete_{key}", value)

    return value