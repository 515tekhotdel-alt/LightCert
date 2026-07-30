"""
Скрипт для проверки загрузки и валидации JSON-файлов базы знаний
"""

import json
import os
from pathlib import Path

# Определяем путь к базе знаний
BASE_DIR = Path(__file__).parent.parent
KNOWLEDGE_BASE_DIR = BASE_DIR / "src" / "data" / "knowledge_base"

# Список файлов для проверки
FILES_TO_CHECK = [
    "classification.json",
    "test_rules.json",
    "test_reference.json",
    "layer_rules.json",
    "material_rules.json",
    "exceptions.json",
    "product_groups.json"
]


def check_json_file(file_path):
    """Проверяет, что файл существует и содержит валидный JSON"""
    try:
        if not file_path.exists():
            return f"❌ Файл не найден: {file_path}"

        with open(file_path, 'r', encoding='utf-8') as f:
            data = json.load(f)

        # Проверяем наличие ключей версии и описания
        if "version" in data and "description" in data:
            return f"✅ {file_path.name} - OK (v{data['version']})"
        else:
            return f"⚠️ {file_path.name} - загружен, но отсутствуют поля version/description"

    except json.JSONDecodeError as e:
        return f"❌ {file_path.name} - ошибка JSON: {e}"
    except Exception as e:
        return f"❌ {file_path.name} - ошибка: {e}"


def main():
    print("=" * 60)
    print("ПРОВЕРКА БАЗЫ ЗНАНИЙ")
    print("=" * 60)
    print(f"Путь: {KNOWLEDGE_BASE_DIR}")
    print()

    results = []
    for filename in FILES_TO_CHECK:
        file_path = KNOWLEDGE_BASE_DIR / filename
        result = check_json_file(file_path)
        results.append(result)
        print(result)

    print()
    print("=" * 60)

    # Подводим итоги
    ok_count = sum(1 for r in results if r.startswith("✅"))
    error_count = sum(1 for r in results if r.startswith("❌"))
    warning_count = sum(1 for r in results if r.startswith("⚠️"))

    print(f"ИТОГ: OK={ok_count}, WARNING={warning_count}, ERROR={error_count}")

    if error_count == 0:
        print("✅ Все файлы загружены успешно!")
    else:
        print("❌ Есть ошибки, исправьте их перед продолжением.")

    print("=" * 60)


if __name__ == "__main__":
    main()