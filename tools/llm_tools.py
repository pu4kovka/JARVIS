TOOLS_FOR_ACTIONS = [
    {
        "type": "function",
        "function": {
            "name": "keyboard_hotkey",
            "description": "Нажать комбинацию клавиш на клавиатуре",
            "parameters": {
                "type": "object",
                "properties": {
                    "keys": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "Список клавиш для нажатия, например ['ctrl', 'c'] или ['alt', 'tab']"
                    }
                },
                "required": ["keys"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "keyboard_type",
            "description": "Напечатать текст на клавиатуре",
            "parameters": {
                "type": "object",
                "properties": {
                    "text": {
                        "type": "string",
                        "description": "Текст для печати"
                    }
                },
                "required": ["text"]
            }
        }
    },
    {
    "type": "function",
    "function": {
        "name": "mouse_click",
        "description": "Кликнуть мышью по координатам на экране. Используй координаты x, y из результата run_omniparser.",
        "parameters": {
            "type": "object",
            "properties": {
                "x": {"type": "integer", "description": "Координата X на экране"},
                "y": {"type": "integer", "description": "Координата Y на экране"},
                "button": {"type": "string", "description": "Кнопка мыши: left, right, middle", "default": "left"},
                "count": {"type": "integer", "description": "Количество кликов, для двойного клика укажи 2", "default": 1}
            },
            "required": ["x", "y"]
        }
    }
    },
    {
        "type": "function",
        "function": {
            "name": "mouse_move",
            "description": "Переместить курсор мыши в указанные координаты экрана",
            "parameters": {
                "type": "object",
                "properties": {
                    "x": {
                        "type": "integer",
                        "description": "Координата X в пикселях"
                    },
                    "y": {
                        "type": "integer",
                        "description": "Координата Y в пикселях"
                    }
                },
                "required": ["x", "y"]
            }
        }
    },
    {
    "type": "function",
    "function": {
        "name": "smart_open_application",
        "description": "Открыть приложение, папку или файл по названию. Сначала ищет среди установленных приложений, затем через поиск по всему компьютеру. Если найдено несколько вариантов — вернёт список, из которого нужно выбрать нужный и открыть через os_open.",
        "parameters": {
            "type": "object",
            "properties": {
                "app_name": {
                    "type": "string",
                    "description": "Название приложения, папки или файла. Например: spotify, chrome, анапа 2010, general bat"
                }
            },
            "required": ["app_name"]
        }
    }
    },
    {
    "type": "function",
    "function": {
        "name": "screenshot_to_clipboard",
        "description": "Сделать скриншот экрана и скопировать в буфер обмена. После вызова можно вставить скриншот через Ctrl+V.",
        "parameters": {
            "type": "object",
            "properties": {},
            "required": []
        }
    }
    },
    {
    "type": "function",
    "function": {
        "name": "run_omniparser",
        "description": "Получить список всех элементов на экране с координатами для клика. Вызывай когда нужно кликнуть на элемент у которого нет хоткея.",
        "parameters": {
            "type": "object",
            "properties": {},
            "required": []
        }
    }
    },
    {
    "type": "function",
    "function": {
        "name": "focus_window",
        "description": "Переключиться на окно по его hwnd из списка открытых окон.",
        "parameters": {
            "type": "object",
            "properties": {
                "hwnd": {
                    "type": "integer",
                    "description": "hwnd окна из списка открытых окон"
                }
            },
            "required": ["hwnd"]
        }
    }
    },
    {
    "type": "function",
    "function": {
        "name": "add_contact",
        "description": "Сохранить контакт пользователя. Используй когда пользователь просит запомнить чей-то никнейм, номер или контакт.",
        "parameters": {
            "type": "object",
            "properties": {
                "app": {
                    "type": "string",
                    "description": "Приложение, например telegram, whatsapp, discord"
                },
                "name": {
                    "type": "string",
                    "description": "Имя контакта как его называет пользователь"
                },
                "contact": {
                    "type": "string",
                    "description": "Никнейм, номер телефона или ID контакта"
                },
                "aliases": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "5 вариаций имени в разных падежах и уменьшительных формах. Например для Андрей: ['андрюха', 'андрюхе', 'андрюше', 'андрюшу', 'андрея']"
                }
            },
            "required": ["app", "name", "contact", "aliases"]
        }
    }
    },
    {
    "type": "function",
    "function": {
        "name": "os_open",
        "description": "Открыть файл или папку по полному пути. Используй когда smart_open_application вернул несколько вариантов и нужно выбрать конкретный.",
        "parameters": {
            "type": "object",
            "properties": {
                "file_path": {
                    "type": "string",
                    "description": "Полный путь к файлу или папке, например D:\\Photos\\Анапа 2010"
                }
            },
            "required": ["file_path"]
        }
    }
    }
]


