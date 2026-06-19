import requests
from config import OLLAMA_EMBED_URL, OLLAMA_EMBED_MODEL
from resources import get_qdrant
from decorators import timer


@timer
def get_embedding(text: str) -> list:
    """Получает векторное представление текста через embedding-модель Ollama.

    :param text: текст для векторизации
    :return: список float-чисел — вектор эмбеддинга
    """
    response = requests.post(OLLAMA_EMBED_URL, json={
        "model": OLLAMA_EMBED_MODEL,
        "input": text
    })
    return response.json()["embeddings"][0]


@timer
def search_hotkey(query: str) -> list:
    """Ищет наиболее подходящие хоткеи в Qdrant по смысловой близости к запросу.

    :param query: пользовательский запрос (например, "сделай скриншот")
    :return: список из не более 3 найденных хоткеев с полями app, action,
        hotkey, context и score (релевантность)
    """
    client = get_qdrant()
    vector = get_embedding(query)

    results = client.query_points(
        collection_name="hotkeys",
        query=vector,
        limit=3
    )
    found = []
    for r in results.points:
        found.append({
            "app": r.payload.get("app", ""),
            "action": r.payload.get("action", ""),
            "hotkey": r.payload.get("hotkey", ""),
            "context": r.payload.get("context", ""),
            "score": round(r.score, 2)
        })
    return found