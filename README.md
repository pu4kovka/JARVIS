# JARVIS — голосовой ассистент для Windows

Голосовой ассистент: слушает wake word "jarvis", распознаёт речь, отвечает
через LLM, умеет искать в интернете, управлять компьютером (открывать
приложения, кликать, нажимать хоткеи) и озвучивает ответы голосом Джарвиса.

## Архитектура

```
main.py
  → wake_word()          слушает микрофон, ждёт слово "jarvis" (Porcupine)
  → listen_user_ask()    записывает голос, транскрибирует через Whisper
  → chat_llm_func()      отправляет текст в чат-модель (Ollama)
      → [SEARCH]         ищет в интернете
      → [HELP]           запускает агента управления компьютером
          → tool calls   вызывает функции из tools_func.py
  → play_tts_realtime()  озвучивает ответ через AllTalk TTS
```

Хоткеи приложений ищутся через семантический поиск в Qdrant (по эмбеддингам
запроса), а не точным совпадением текста.

## Из чего состоит система

Ассистент — это не один процесс, а несколько независимых сервисов, которые
работают параллельно и общаются друг с другом через localhost. Без любого
из них часть функциональности не заработает, но систему можно поднимать и
проверять по частям.

| Компонент | Зачем | Где взять |
|---|---|---|
| Этот репозиторий | Основной код ассистента | `git clone` |
| Ollama | LLM-модели для чата и эмбеддингов | https://ollama.com |
| Qdrant | Векторный поиск хоткеев | Docker-образ |
| AllTalk TTS | Озвучка ответа голосом Джарвиса | отдельный репозиторий |
| OmniParser | Разметка экрана для клика без хоткея | отдельный репозиторий |
| Everything | Поиск файлов по всему диску | сторонняя программа + DLL |

---

## Шаг 1 — клонировать репозиторий и поставить зависимости

Понадобится [Anaconda](https://www.anaconda.com/download) или
[Miniconda](https://docs.conda.io/en/latest/miniconda.html), Python 3.10.

```bash
git clone https://github.com/ТВОЙ_НИК/ТВОЙ_РЕПО.git
cd ТВОЙ_РЕПО

conda create -n jarvis python=3.10 -y
conda activate jarvis

pip install -r requirements.txt
```

Если есть NVIDIA GPU и нужен ускоренный Whisper — поставь `torch` с CUDA
по инструкции с https://pytorch.org/get-started/locally/ **до**
`pip install -r requirements.txt`, иначе можно получить CPU-only сборку.

---

## Шаг 2 — настроить переменные окружения и личные файлы

```bash
cp .env.example .env
cp contacts.example.json contacts.json
```

`contacts.json` и `.env` — личные файлы, в `.gitignore` они уже исключены
из git, редактируй их только локально.

Открой `.env` и заполни:

- **Пути под свою машину** — `PYTHON_OMNIPARSER_PATH`,
  `OMNIPARSER_SCRIPT_PATH`, `CONTACT_JSON`, `EVERYTHING_DLL_PATH`
- **API-ключи**, которые реально используешь (остальные можно оставить
  пустыми — сервис, для которого ключ не задан, просто не будет вызываться)
- **Адреса сервисов**, если меняешь порты по умолчанию — `OLLAMA_URL`,
  `ALLTALK_TTS_URL`

---

## Шаг 3 — Qdrant (поиск хоткеев)

Нужен [Docker Desktop](https://www.docker.com/products/docker-desktop/).

```bash
docker compose up -d
curl http://localhost:6333/healthz
```

Загрузи хоткеи в базу (один раз после первого поднятия Qdrant):

```bash
conda activate jarvis
python manage_hotkeys.py
```

Перед запуском раскомментируй нужные строки в `if __name__ == "__main__":`
внизу `manage_hotkeys.py`, для первого раза обычно это:
```python
create_collections()
load_hotkeys("windows_hotkeys.json")
```

---

## Шаг 4 — Ollama (LLM-модели)

Установи Ollama, затем скачай модели:
```bash
ollama pull qwen3:8b
ollama pull nomic-embed-text
```

`gpt-oss:120b-cloud` (экшн-модель) — облачная модель Ollama, требует
отдельной настройки доступа через Ollama Cloud. Можно заменить на любую
локальную модель с поддержкой tool calling в `.env`
(`OLLAMA_ACTION_MODEL`), если облако не нужно.

Проверь, что Ollama слушает `http://localhost:11434` (адрес по умолчанию,
совпадает с `OLLAMA_URL` в `.env`).

---

## Шаг 5 — AllTalk TTS (озвучка голосом Джарвиса)

Отдельное conda-окружение — версии torch/CUDA у AllTalk часто конфликтуют
с основным окружением, поэтому держим их раздельно.

```bash
git clone https://github.com/erew123/alltalk_tts.git D:\alltalk_tts
cd D:\alltalk_tts

conda create -n alltalk python=3.10 -y
conda activate alltalk
pip install -r requirements.txt
```

**Готовый Docker-образ AllTalk не используем** — по словам автора, он
собран третьей стороной на устаревшей ветке и считается нестабильной
бетой, плюс GPU passthrough на Windows без WSL2 добавляет лишнюю сложность
без выгоды. Стандартная conda-установка работает надёжнее.

### Подключение дообученного голоса Джарвиса

Подключи выбранный чекпоинт как активную модель — через раздел
Finetuning/Models в веб-интерфейсе AllTalk (порт 7852, отдельный от TTS
API на 7851), либо копированием файлов в папку моделей, которую сканирует
сервер при старте. Точное расположение зависит от версии — см. README
AllTalk, раздел Finetuning → "Using your finetuned model".


### Запуск

```bash
conda activate alltalk
cd D:\alltalk_tts
start_alltalk.bat
```

Сервер должен слушать `http://127.0.0.1:7851` (TTS API) и
`http://127.0.0.1:7852` (веб-интерфейс) — адрес TTS API настраивается в
`.env` (`ALLTALK_TTS_URL`), если у тебя другой порт.

Держи этот процесс запущенным в отдельном терминале параллельно с
основным `main.py` — это два независимых процесса в разных
conda-окружениях.

---

## Шаг 6 — OmniParser (клик по элементам без хоткея)

Отдельный репозиторий со своим conda-окружением.

```bash
git clone https://github.com/microsoft/OmniParser.git D:\OmniParser
cd D:\OmniParser

conda create -n omni python=3.12 -y
conda activate omni
pip install -r requirements.txt
```

Дальше следуй README самого OmniParser для скачивания весов модели
(`weights/`) — без них запуск упадёт.

Запускать отдельно не нужно — `resources.py` сам стартует OmniParser
подпроцессом при первом вызове `run_omniparser`, если он ещё не запущен
(путь к python.exe и скрипту берутся из `.env`).

---

## Шаг 7 — Everything (поиск файлов по всему диску)

Используется в `smart_open_application`, когда нужного приложения нет в
списке установленных программ.

1. Скачай и установи [Everything](https://www.voidtools.com/ru-ru/downloads/)
2. Скачай Everything SDK (там же на сайте, раздел SDK) — внутри лежит
   `Everything64.dll`
3. Положи DLL куда удобно и укажи путь в `.env` (`EVERYTHING_DLL_PATH`)
4. Сам Everything должен быть запущен в фоне (он обычно стартует с
   Windows автоматически после установки) — DLL обращается к его
   индексу через уже работающий процесс

---

## Проверка перед первым запуском

Быстрый чеклист — что должно быть запущено/готово к моменту запуска
`main.py`:

- [ ] `docker compose up -d` — Qdrant отвечает на `curl localhost:6333/healthz`
- [ ] Хоткеи загружены (`python manage_hotkeys.py` хотя бы раз)
- [ ] Ollama запущена, модели скачаны (`ollama list` показывает их)
- [ ] AllTalk запущен в своём окружении, слушает 7851
- [ ] Everything запущен в фоне (для поиска файлов)
- [ ] `.env` заполнен, `contacts.json` создан

## Запуск

```bash
conda activate jarvis
python main.py
```

Скажи "jarvis" в микрофон, дождись в логе "Wake word услышан!", затем
произнеси команду.

---

## Структура проекта

```
main.py             точка входа, основной цикл
listener.py         wake word + запись и транскрипция речи
chat_llm.py         разговорная модель, теги [SEARCH]/[HELP]
action_llm.py       агент управления компьютером, tool calls
tools_func.py       функции-инструменты (клик, хоткей, открытие приложений)
llm_tools.py        JSON-схемы инструментов для модели
qdrant/qdrant.py    поиск хоткеев по смыслу (рантайм)
manage_hotkeys.py   разовые скрипты загрузки/удаления хоткеев в Qdrant
speaker.py          стриминг и проигрывание TTS-аудио
resources.py        ленивая инициализация тяжёлых объектов (Whisper, Qdrant, Porcupine, OmniParser)
decorators.py       @timer для замера скорости функций
config.py           все настройки, читает .env
docker-compose.yaml только Qdrant — остальные сервисы не докеризованы (см. почему в Шаге 5)
contacts.example.json  шаблон для contacts.json (личные данные, не в git)
.env.example        шаблон для .env (секреты и пути, не в git)
```

## Известные ограничения

- AllTalk и OmniParser запускаются как отдельные процессы вручную, не
  автоматизированы через docker-compose — см. объяснение в Шаге 5.
- Произношение русского текста зависит от языка тренировочных сэмплов
  voice-модели — английский датасет даёт акцент даже при выбранном
  `Language: Russian` в AllTalk.
- Управление компьютером (`tools_func.py`) использует Windows API
  (`pywin32`, `pyautogui`) — на других ОС не работает.