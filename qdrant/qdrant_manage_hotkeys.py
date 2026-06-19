"""Скрипты для управления коллекцией хоткеев в Qdrant.

Это не часть основного потока ассистента (chat_llm.py / action_llm.py
ничего отсюда не импортируют). Запускать вручную, когда нужно:
    - создать коллекцию в первый раз
    - загрузить новый набор хоткеев из JSON
    - удалить/перезагрузить хоткеи конкретного приложения

Пример запуска:
    python manage_hotkeys.py
(раскомментируй нужный вызов в самом низу файла перед запуском)
"""
import json
import uuid
from qdrant_client.models import VectorParams, Distance, PointStruct, Filter, FieldCondition, MatchValue

from resources import get_qdrant
from qdrant import get_embedding


def create_collections() -> None:
    """Создаёт коллекцию hotkeys в Qdrant, если она ещё не существует."""
    client = get_qdrant()
    existing = [c.name for c in client.get_collections().collections]
    if "hotkeys" not in existing:
        client.create_collection(
            collection_name="hotkeys",
            vectors_config=VectorParams(size=768, distance=Distance.COSINE)
        )


def build_search_text(item: dict) -> str:
    """Формирует текст для векторизации хоткея из его полей.

    :param item: словарь с полями action, app, synonyms, context, NOT_for
    :return: единый текстовый блок для get_embedding
    """
    synonyms = ", ".join(item.get("synonyms", []))
    not_for = ", ".join(item.get("NOT_for", []))
    return f"""
            Действие: {item['action']}
            Синонимы: {synonyms}
            Контекст: {item.get('context', '')}
            Приложение: {item['app']}
            НЕ для: {not_for}
            """.strip()


def load_hotkeys(json_path: str) -> None:
    """Загружает хоткеи из JSON-файла в коллекцию Qdrant.

    :param json_path: путь к JSON-файлу со списком хоткеев
    """
    client = get_qdrant()

    with open(json_path, "r", encoding="utf-8") as f:
        hotkeys = json.load(f)

    points = []
    for item in hotkeys:
        text = build_search_text(item)
        vector = get_embedding(text)
        points.append(PointStruct(
            id=str(uuid.uuid4()),
            vector=vector,
            payload=item
        ))
        print(f"Обработано: {item['app']} — {item['action']}")

    client.upsert(collection_name="hotkeys", points=points)
    print(f"✅ Загружено {len(points)} хоткеев")


def delete_app_hotkeys(app_name: str) -> None:
    """Удаляет все хоткеи конкретного приложения из коллекции.

    :param app_name: название приложения (например, "Spotify")
    """
    client = get_qdrant()
    client.delete(
        collection_name="hotkeys",
        points_selector=Filter(
            must=[
                FieldCondition(
                    key="app",
                    match=MatchValue(value=app_name.capitalize())
                )
            ]
        )
    )


def reload_app_hotkeys(json_path: str, app_name: str) -> None:
    """Полностью перезагружает хоткеи конкретного приложения из JSON-файла.

    Удаляет старые записи этого приложения и загружает их заново —
    удобно при правке хоткеев одного приложения без пересборки всей коллекции.

    :param json_path: путь к JSON-файлу со списком хоткеев
    :param app_name: название приложения, которое нужно перезагрузить
    """
    client = get_qdrant()
    delete_app_hotkeys(app_name)

    with open(json_path, "r", encoding="utf-8") as f:
        hotkeys = json.load(f)

    hotkeys = [h for h in hotkeys if h["app"].lower() == app_name.lower()]

    points = []
    for item in hotkeys:
        text = build_search_text(item)
        vector = get_embedding(text)
        points.append(PointStruct(
            id=str(uuid.uuid4()),
            vector=vector,
            payload=item
        ))
        print(f"Обработано: {item['app']} — {item['action']}")

    client.upsert(collection_name="hotkeys", points=points)
    print(f"✅ Загружено {len(points)} хоткеев для {app_name}")


if __name__ == "__main__":
    # create_collections()
    # load_hotkeys("windows_hotkeys.json")
    # reload_app_hotkeys("windows_hotkeys.json", "Spotify")
    # delete_app_hotkeys("Spotify")
    pass