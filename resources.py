import time
import json
import torch
import requests
import subprocess
from config import *

_qdrant = None
_whisper = None
_porcupine = None
_installed_apps = None
_omniparser_process = None
_omniparser_client = None
_contacts = None

def get_qdrant():
    global _qdrant
    if _qdrant is None:
        from qdrant_client import QdrantClient
        _qdrant = QdrantClient("localhost", port=6333)
    return _qdrant

def get_whisper():
    global _whisper
    if _whisper is None:
        from faster_whisper import WhisperModel
        device = "cuda" if torch.cuda.is_available() else "cpu"
        _whisper = WhisperModel("small", device=device, compute_type="int8")
    return _whisper

def get_porcupine():
    global _porcupine
    if _porcupine is None:
        import pvporcupine
        _porcupine = pvporcupine.create(
            access_key=porcupine_api,
            keywords=["jarvis"]
        )
    return _porcupine

def get_installed_apps():
    global _installed_apps
    if _installed_apps is None:
        import winreg, os
        def scan_installed_apps():
            apps = {}
    
            for hkey, reg_path in UNINSTALL_PATHS:
                try:
                    key = winreg.OpenKey(hkey, reg_path)
                    for i in range(winreg.QueryInfoKey(key)[0]):
                        try:
                            subkey_name = winreg.EnumKey(key, i)
                            subkey = winreg.OpenKey(key, subkey_name)
                            
                            try:
                                name, _ = winreg.QueryValueEx(subkey, "DisplayName")
                                
                                # Пробуем получить путь запуска
                                exe_path = None
                                try:
                                    exe_path, _ = winreg.QueryValueEx(subkey, "DisplayIcon")
                                    exe_path = exe_path.split(",")[0].strip('"')
                                except:
                                    pass
                                
                                if not exe_path:
                                    try:
                                        install_loc, _ = winreg.QueryValueEx(subkey, "InstallLocation")
                                        if install_loc:
                                            # Ищем exe в папке установки
                                            for f in os.listdir(install_loc):
                                                if f.endswith(".exe") and name.lower() in f.lower():
                                                    exe_path = os.path.join(install_loc, f)
                                                    break
                                    except:
                                        pass
                                
                                if name and exe_path and os.path.exists(exe_path):
                                    apps[name.lower()] = exe_path
                            except:
                                pass
                        except:
                            continue
                except:
                    continue
            
            return apps
        _installed_apps = scan_installed_apps()
    return _installed_apps

def start_omniparser():
    global _omniparser_process, _omniparser_client

    if _omniparser_process is not None and _omniparser_client is not None:
        return _omniparser_process, _omniparser_client
    
    if _omniparser_process is None:
        _omniparser_process = subprocess.Popen(
            [PYTHON_OMNIPARSER_PATH, OMNIPARSER_SCRIPT_PATH],
            cwd=r"D:\OmniParser",
            text=True, encoding="utf-8", errors="replace"
        )

    for _ in range(60):
        try:
            response = requests.get("http://127.0.0.1:7861", timeout=1)
            if response.status_code == 200:
                break
        except:
            pass
        time.sleep(0.5)
    
    if _omniparser_client is None:
        from gradio_client import Client
        _omniparser_client = Client("http://127.0.0.1:7861")
    
    return _omniparser_process, _omniparser_client


def load_contacts():
    global _contacts
    try:
        with open(CONTACT_JSON, "r",  encoding="utf-8") as f:
            _contacts = json.load(f)
    except FileNotFoundError:
        _contacts = []
    return _contacts