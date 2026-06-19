import os
import tempfile

import numpy as np
import sounddevice as sd
from loguru import logger
import scipy.io.wavfile as wav

from resources import get_whisper, get_porcupine

SAMPLERATE = 16000
SILENCE_THRESHOLD = 600
SILENCE_LIMIT_SEC = 2

_whisper_model = get_whisper()
_porcupine = get_porcupine()

FRAME_LENGTH = _porcupine.frame_length
MAX_SILENT_CHUNKS = int(SILENCE_LIMIT_SEC * (SAMPLERATE // FRAME_LENGTH))


def wake_word() -> None:
    """Блокирует выполнение, пока не услышит wake word 'jarvis' через микрофон."""
    logger.info("Жду wake word 'jarvis'...")
    with sd.InputStream(samplerate=SAMPLERATE, channels=1, dtype="int16") as stream:
        while True:
            chunk, _ = stream.read(FRAME_LENGTH)
            if _porcupine.process(chunk.flatten().tolist()) == 0:
                logger.success("Wake word услышан!")
                break


def listen_user_ask() -> str:
    """Записывает голосовую команду пользователя до паузы и транскрибирует её.

    Запись останавливается, когда тишина длится дольше SILENCE_LIMIT_SEC секунд.
    Временный wav-файл создаётся через tempfile и удаляется после транскрипции.

    :return: распознанный текст команды
    """
    audio_chunks = []
    silence_chunks = 0

    with sd.InputStream(samplerate=SAMPLERATE, channels=1, dtype="int16") as stream:
        while True:
            chunk, _ = stream.read(FRAME_LENGTH)
            audio_chunks.append(chunk)

            if np.abs(chunk).mean() < SILENCE_THRESHOLD:
                silence_chunks += 1
            else:
                silence_chunks = 0

            if silence_chunks > MAX_SILENT_CHUNKS:
                break

    audio = np.concatenate(audio_chunks)

    tmp_path = tempfile.mktemp(suffix=".wav")
    try:
        wav.write(tmp_path, SAMPLERATE, audio)

        segments, _ = _whisper_model.transcribe(tmp_path, language="ru")
        text = "".join(seg.text for seg in segments).strip()
        logger.info(f"Команда: {text}")

        return text
    finally:
        if os.path.exists(tmp_path):
            os.remove(tmp_path)