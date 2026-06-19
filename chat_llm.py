import re
import json
import requests
from loguru import logger

from qdrant.qdrant import search_hotkey
from config import OLLAMA_CHAT_MODEL, OLLAMA_URL, OLLAMA_CHAT_MODEL_SYSTEM_PROMT
from concurrent.futures import ThreadPoolExecutor
from tools.tools_func import search_and_extract
from action_llm import action_llm_func


messages = [{"role": "system", "content": OLLAMA_CHAT_MODEL_SYSTEM_PROMT}]
MAX_HISTORY = 20
executor = ThreadPoolExecutor(max_workers=3)


def add_message(role: str, content: str) -> None:
    """Добавляет сообщение в историю чата и обрезает её при превышении лимита.

    :param role: роль отправителя ("user" / "assistant" / "system")
    :param content: текст сообщения
    """
    messages.append({"role": role, "content": content})
    if len(messages) > MAX_HISTORY + 1:
        messages[1:] = messages[-MAX_HISTORY:]


def stream_response(callback, user_query: str = "") -> None:
    """Стримит ответ чат-модели, ловит теги [SEARCH]/[HELP] и отправляет готовые фразы в TTS.

    Параллельно с запросом к чат-модели запускает поиск хоткеев в фоне —
    если ответ содержит [HELP], уже посчитанный результат передаётся в
    action_llm_func, чтобы не дублировать обращение к Qdrant.

    :param callback: функция, вызываемая с готовым кусочком текста для озвучки
    :param user_query: исходный запрос пользователя (пустая строка для веток
        типа handle_search, где хоткеи не нужны)
    """
    hotkeys_future = executor.submit(search_hotkey, user_query) if user_query else None

    response = requests.post(OLLAMA_URL, json={
        "model": OLLAMA_CHAT_MODEL,
        "messages": messages,
        "think": False,
        "stream": True,
    })

    if response.status_code != 200:
        logger.error(f"Ollama (chat model) вернула {response.status_code}: {response.text}")
        if callback:
            callback("Прошу прощения, сэр, возникла техническая неполадка.")
        return

    buffer = ""
    assistant_text = ""
    action_fired = False

    for line in response.iter_lines():
        if not line:
            continue
        try:
            chunk = json.loads(line)
        except json.JSONDecodeError:
            continue

        token = chunk.get("message", {}).get("content", "")
        if not token:
            continue

        assistant_text += token
        buffer += token

        if not action_fired and len(assistant_text) <= 20:
            if "[SEARCH]" in assistant_text:
                action_fired = True
                logger.info("Поймал [SEARCH] — запускаю поиск в фоне")
                executor.submit(handle_search, user_query, callback)
                assistant_text = assistant_text.replace("[SEARCH]", "")
                buffer = buffer.replace("[SEARCH]", "")

            elif "[HELP]" in assistant_text:
                action_fired = True
                logger.info("Поймал [HELP] — запускаю action_model в фоне")
                executor.submit(action_llm_func, user_query, hotkeys_future)
                assistant_text = assistant_text.replace("[HELP]", "")
                buffer = buffer.replace("[HELP]", "")

        if re.search(r'[.!?]', buffer):
            clean = buffer.strip()
            if clean and callback:
                callback(clean)
            buffer = ""

    if buffer.strip() and callback:
        callback(buffer.strip())

    add_message("assistant", assistant_text)


def chat_llm_func(user_query: str, callback=None) -> None:
    """Точка входа для обработки одной голосовой команды пользователя.

    :param user_query: распознанный текст команды
    :param callback: функция озвучки готовых фраз (например, play_tts_realtime)
    """
    add_message("user", user_query)
    stream_response(callback, user_query)


def handle_search(user_query: str, callback) -> None:
    """Выполняет веб-поиск и просит модель кратко озвучить результат.

    :param user_query: исходный запрос пользователя, по которому велся поиск
    :param callback: функция озвучки готовых фраз
    """
    search_result = search_and_extract(user_query)
    add_message("user", f"Результат поиска. Озвучь кратко {search_result}")
    stream_response(callback)