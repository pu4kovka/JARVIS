import os
import json
import time
import base64
import ctypes
import win32gui
import win32con
import win32api
import pyautogui
import subprocess
import win32process
import win32clipboard
from io import BytesIO
from PIL import Image

from config import SCREENSHOT_PATH, CONTACT_JSON, EVERYTHING_DLL_PATH
from gradio_client import handle_file
from resources import start_omniparser, get_installed_apps, load_contacts
from pynput.keyboard import Key, Controller as KeyboardController
from decorators import timer

_keyboard = KeyboardController()
keymap = {
    'ctrl': Key.ctrl,
    'alt': Key.alt,
    'shift': Key.shift,
    'win': Key.cmd,
    'tab': Key.tab,
    'enter': Key.enter,
    'esc': Key.esc,
    'space': Key.space,
    'backspace': Key.backspace,
    'delete': Key.delete,
    'up': Key.up,
    'down': Key.down,
    'left': Key.left,
    'right': Key.right,
    'f1': Key.f1, 'f2': Key.f2, 'f3': Key.f3, 'f4': Key.f4,
    'f5': Key.f5, 'f6': Key.f6, 'f7': Key.f7, 'f8': Key.f8,
}


# ======================= ФУНКЦИИ ДЛЯ УПРАВЛЕНИЯ КОМПОМ =======================

@timer
def keyboard_hotkey(keys: list) -> str:
    """Нажимает и отпускает комбинацию клавиш по очереди.

    :param keys: список клавиш, например ['ctrl', 'c'] или ['alt', 'tab']
    :return: сообщение о результате
    """
    mapped = [keymap.get(k.lower(), k) for k in keys]

    for key in mapped:
        _keyboard.press(key)
        time.sleep(0.1)

    for key in reversed(mapped):
        _keyboard.release(key)
        time.sleep(0.1)

    return f"Нажата комбинация: {' + '.join(keys)}"


@timer
def keyboard_type(text) -> str:
    """Печатает текст на клавиатуре.

    :param text: текст для печати (строка или список строк, которые склеятся пробелом)
    :return: сообщение о результате
    """
    if isinstance(text, list):
        text = " ".join(text)

    _keyboard.type(text)
    return "Текст напечатан"


@timer
def mouse_click(x: int, y: int, button: str = "left", count: int = 1) -> str:
    """Кликает мышью по указанным координатам экрана.

    :param x: координата X
    :param y: координата Y
    :param button: кнопка мыши ("left", "right", "middle")
    :param count: количество кликов (2 для двойного клика)
    :return: сообщение о результате
    """
    pyautogui.click(x=x, y=y, button=button, clicks=count, duration=0.3)
    return f"Клик ({button}, x{count}) по координатам ({x}, {y})"


@timer
def mouse_move(x: int, y: int) -> str:
    """Перемещает курсор мыши в указанные координаты экрана.

    :param x: координата X
    :param y: координата Y
    :return: сообщение о результате
    """
    pyautogui.moveTo(x, y, duration=0.5)
    return f"Курсор перемещён в ({x}, {y})"


@timer
def smart_open_application(app_name: str) -> str:
    """Открывает приложение, папку или файл по названию.

    Сначала ищет среди установленных приложений (точное и частичное совпадение
    имени), затем через системный поиск (Everything) по всему компьютеру.

    :param app_name: название приложения, папки или файла
    :return: сообщение о результате; если найдено несколько вариантов —
        список путей, из которых нужно выбрать один и открыть через os_open
    """
    installed_apps = get_installed_apps()

    if app_name.lower() in installed_apps:
        subprocess.Popen(installed_apps[app_name.lower()])
        return f"Приложение {app_name} открыто"

    for name, path in installed_apps.items():
        if app_name.lower() in name:
            subprocess.Popen(path)
            return f"Приложение {name} открыто"

    paths = get_path_info(app_name)

    if len(paths) == 1:
        os.startfile(paths[0])
        return f"Открыт файл: {paths[0]}"

    if len(paths) > 1:
        return f"Найдено несколько результатов {paths}. Выбери нужный путь и запусти его через функцию os_open"

    return "Ничего не найдено"


# ======================= СКРИНШОТ =======================

@timer
def get_screenshot(model: str = "base64"):
    """Делает скриншот экрана в одном из трёх форматов.

    :param model: "file" — сохранить в SCREENSHOT_PATH, "clipboard" — скопировать
        в буфер обмена, "base64" (по умолчанию) — вернуть как base64-строку
    :return: base64-строка для model="base64", иначе None
    """
    screenshot = pyautogui.screenshot()

    if model == "file":
        screenshot.save(SCREENSHOT_PATH)
        return None

    if model == "clipboard":
        byte = BytesIO()
        screenshot.save(byte, format="BMP")
        data = byte.getvalue()[14:]
        win32clipboard.OpenClipboard()
        win32clipboard.EmptyClipboard()
        win32clipboard.SetClipboardData(win32clipboard.CF_DIB, data)
        win32clipboard.CloseClipboard()
        return None

    byte = BytesIO()
    screenshot.save(byte, format="PNG")
    return base64.b64encode(byte.getvalue()).decode()


def screenshot_to_clipboard() -> str:
    """Делает скриншот экрана и копирует его в буфер обмена.

    :return: сообщение о результате
    """
    get_screenshot(model="clipboard")
    return "Скриншот скопирован в буфер обмена"


@timer
def run_omniparser() -> list:
    """Получает список интерактивных элементов на экране с координатами для клика.

    Запускает OmniParser, делает скриншот и прогоняет его через модель,
    которая размечает элементы интерфейса с их координатами и описанием.

    :return: список словарей {id, content, interactivity, x, y}
    """
    _, client = start_omniparser()
    get_screenshot(model="file")
    image = Image.open(SCREENSHOT_PATH)
    w, h = image.size

    response = client.predict(
        image_input=handle_file(SCREENSHOT_PATH),
        box_threshold=0.05,
        iou_threshold=0.1,
        use_paddleocr=False,
        imgsz=640,
        api_name="/process"
    )

    elements = []
    parsed_content_list = json.loads(response[1])
    for i, data in enumerate(parsed_content_list):
        x1, y1, x2, y2 = data["bbox"]
        elements.append({
            "id": i,
            "content": data["content"],
            "interactivity": data["interactivity"],
            "x": (x1 + x2) / 2 * w,
            "y": (y1 + y2) / 2 * h
        })
    return elements


@timer
def focus_window(hwnd: int) -> str:
    """Переключает фокус на окно по его hwnd, перебирая несколько способов.

    Пробует по очереди: AttachThreadInput, ShowWindow, и симуляцию нажатия Alt
    (Windows разрешает SetForegroundWindow только после реального ввода
    пользователя, поэтому первые два способа не всегда срабатывают).

    :param hwnd: идентификатор окна из списка открытых окон
    :return: сообщение о результате
    """
    try:
        if win32gui.IsIconic(hwnd):
            win32gui.ShowWindow(hwnd, win32con.SW_RESTORE)

        current_thread = win32api.GetCurrentThreadId()
        target_thread = win32process.GetWindowThreadProcessId(hwnd)[0]

        if current_thread != target_thread:
            win32process.AttachThreadInput(current_thread, target_thread, True)

        win32gui.SetForegroundWindow(hwnd)
        win32gui.BringWindowToTop(hwnd)

        if current_thread != target_thread:
            win32process.AttachThreadInput(current_thread, target_thread, False)

        return "Окно активировано"

    except Exception:
        try:
            win32gui.ShowWindow(hwnd, win32con.SW_SHOW)
            win32gui.SetForegroundWindow(hwnd)
            return "Окно активировано"

        except Exception:
            try:
                win32api.keybd_event(win32con.VK_MENU, 0, 0, 0)
                win32api.keybd_event(win32con.VK_MENU, 0, win32con.KEYEVENTF_KEYUP, 0)
                win32gui.SetForegroundWindow(hwnd)
                return "Окно активировано"

            except Exception as e:
                return f"Не удалось активировать окно: {e}"


def add_contact(app: str, name: str, contact: str, aliases: list) -> str:
    """Сохраняет новый контакт в CONTACT_JSON.

    :param app: приложение (telegram, whatsapp, discord и т.п.)
    :param name: имя контакта, как его называет пользователь
    :param contact: никнейм, номер телефона или ID контакта
    :param aliases: вариации имени в разных падежах/формах для поиска
    :return: сообщение о результате
    """
    try:
        with open(CONTACT_JSON, "r", encoding="utf-8") as f:
            contacts = json.load(f)
    except FileNotFoundError:
        contacts = []

    contacts.append({
        "name": name.lower(),
        "app": app.lower(),
        "contact": contact,
        "aliases": [a.lower() for a in aliases]
    })

    with open(CONTACT_JSON, "w", encoding="utf-8") as f:
        json.dump(contacts, f, ensure_ascii=False, indent=2)

    load_contacts()
    return f"Контакт {name} сохранён"


def get_path_info(search: str) -> list:
    """Ищет файлы и папки по всему компьютеру через Everything.

    :param search: поисковый запрос (название файла/папки)
    :return: список найденных полных путей
    """
    everything_dll = ctypes.WinDLL(EVERYTHING_DLL_PATH)

    everything_dll.Everything_SetSearchW(search)
    everything_dll.Everything_SetRequestFlags(0x00000004)
    everything_dll.Everything_QueryW(1)

    num_results = everything_dll.Everything_GetNumResults()

    paths_list = []
    for i in range(num_results):
        buffer = ctypes.create_unicode_buffer(260)
        everything_dll.Everything_GetResultFullPathNameW(i, buffer, 260)
        paths_list.append(buffer.value)

    return paths_list


def os_open(file_path: str) -> str:
    """Открывает файл или папку по полному пути через системный обработчик.

    :param file_path: полный путь к файлу или папке
    :return: сообщение о результате
    """
    if not os.path.exists(file_path):
        return f"Файл не найден {file_path}"

    os.startfile(file_path)
    return f"Открыт: {file_path}"


# ======================= РЕЕСТР ФУНКЦИЙ ДЛЯ МОДЕЛИ =======================

FUNCTIONS_FOR_ACTION_MODEL = {
    "keyboard_hotkey": keyboard_hotkey,
    "keyboard_type": keyboard_type,
    "mouse_click": mouse_click,
    "mouse_move": mouse_move,
    "smart_open_application": smart_open_application,
    "os_open": os_open,
    "run_omniparser": run_omniparser,
    "focus_window": focus_window,
    "screenshot_to_clipboard": screenshot_to_clipboard,
    "add_contact": add_contact,
}