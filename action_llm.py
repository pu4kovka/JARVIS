import time
from concurrent.futures import Future

import requests
import win32gui
from rapidfuzz import fuzz
from loguru import logger

from qdrant.qdrant import search_hotkey
from tools.llm_tools import TOOLS_FOR_ACTIONS
from tools.tools_func import FUNCTIONS_FOR_ACTION_MODEL
from config import OLLAMA_ACTION_MODEL, OLLAMA_URL, OLLAMA_ACTION_MODEL_SYSTEM_PROMT
from decorators import timer
from resources import load_contacts


def trim_messages(messages: list, keep_last: int = 6) -> list:
    """Сокращает историю сообщений, оставляя system-сообщения и последние keep_last реплик.

    :param messages: полный список сообщений
    :param keep_last: сколько последних не-системных сообщений оставить
    :return: укороченный список сообщений
    """
    system = [m for m in messages if m["role"] == "system"]
    rest = [m for m in messages if m["role"] != "system"]
    return system + rest[-keep_last:]


@timer
def get_contact(user_question: str) -> str | None:
    """Ищет в контактах человека, похожего по имени на упомянутого в вопросе.

    :param user_question: текст запроса пользователя
    :return: строка-подсказка модели с приложением и контактом, либо None
    """
    contacts = load_contacts()

    best = None
    best_score = 0

    for c in contacts:
        names_to_check = [c["name"]] + c.get("aliases", [])

        for name in names_to_check:
            score = fuzz.partial_ratio(name, user_question.lower())
            if score > best_score:
                best_score = score
                best = c

    if best_score > 70:
        return f'Контакт найден. В поиске приложения {best["app"]} ВАЖНО!!! никнейм для поиска: {best["contact"]}'

    return None


@timer
def open_windows_info() -> list:
    """Собирает список заголовков и hwnd всех видимых окон Windows.

    :return: список словарей {"title": ..., "hwnd": ...}
    """
    def callback(hwnd, windows):
        if win32gui.IsWindowVisible(hwnd) and win32gui.GetWindowText(hwnd):
            title = win32gui.GetWindowText(hwnd)
            if title not in ("Настройки", "Параметры", "Интерфейс ввода Windows", "Programm Manager"):
                windows.append({"title": title, "hwnd": hwnd})

    windows = []
    win32gui.EnumWindows(callback, windows)
    return windows


def _resolve_hotkeys(user_question: str, hotkeys_future: Future | None) -> list:
    """Возвращает результат поиска хоткеев — из готового Future или считает заново.

    Если хоткеи уже считаются в фоне (Future передан из chat_llm.py, где поиск
    запускается параллельно со стримом ответа чат-модели), просто дожидаемся
    результата вместо повторного похода в Qdrant.

    :param user_question: текст запроса пользователя (для запасного варианта)
    :param hotkeys_future: Future с результатом search_hotkey, либо None
    :return: список найденных хоткеев
    """
    if hotkeys_future is not None:
        try:
            return hotkeys_future.result(timeout=10)
        except Exception as e:
            logger.warning(f"Не удалось получить хоткеи из фона: {e}")
            return search_hotkey(user_question)

    return search_hotkey(user_question)


@timer
def action_llm_func(user_question: str, hotkeys_future: Future | None = None) -> None:
    """Запускает агента управления компьютером: собирает контекст и вызывает tool calls.

    :param user_question: текст команды пользователя
    :param hotkeys_future: опциональный Future с заранее запущенным поиском хоткеев
        (передаётся из chat_llm.py, чтобы не считать эмбеддинг дважды)
    """
    open_windows = open_windows_info()
    hotkeys = _resolve_hotkeys(user_question, hotkeys_future)
    contact = get_contact(user_question)

    promt = OLLAMA_ACTION_MODEL_SYSTEM_PROMT.format(
        open_windows=open_windows,
        hotkeys=hotkeys,
    )

    if contact:
        user_question = f"{user_question}\n\n{contact}"

    messages = [
        {"role": "system", "content": promt},
        {"role": "user", "content": user_question}
    ]

    messages = trim_messages(messages)

    while True:
        start = time.perf_counter()
        response = requests.post(OLLAMA_URL, json={
            "model": OLLAMA_ACTION_MODEL,
            "messages": messages,
            "tools": TOOLS_FOR_ACTIONS,
            "stream": False,
            "thinking": False
        })

        if response.status_code != 200:
            logger.error(f"Ollama (action model) вернула {response.status_code}: {response.text}")
            return

        message = response.json()["message"]
        end = time.perf_counter()
        logger.debug(f"{__name__} одна из итераций отработала за {end - start:.4f}")
        messages.append(message)

        if message.get("tool_calls"):
            for tool_call in message["tool_calls"]:
                func_name = tool_call["function"]["name"]
                func_args = tool_call["function"]["arguments"]
                logger.info(f"Вызвана функция {func_name} с аргументами {func_args}")

                func = FUNCTIONS_FOR_ACTION_MODEL.get(func_name)
                if func is None:
                    result = f"Неизвестная функция: {func_name}"
                else:
                    try:
                        result = func(**func_args)
                    except Exception as e:
                        result = f"Ошибка при выполнении {func_name}: {e}"

                messages.append({
                    "role": "tool",
                    "content": str(result)
                })
        else:
            break


if __name__ == "__main__":
    action_llm_func("Сделай скриншот в спотифае, а затем отправь его в чат темычу")