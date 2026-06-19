import io
import struct
import requests
import numpy as np
import sounddevice as sd
from urllib.parse import urlencode

from config import ALLTALK_TTS_URL


def parse_wav_header(stream: io.BytesIO) -> tuple:
    """Читает WAV заголовок и возвращает параметры аудио.

    :param stream: байтовый поток, содержащий минимум 44 байта WAV-заголовка
    :return: тапл (sample_rate, num_channels, bits_per_sample)
    """
    header = stream.read(44)  

    if header[:4] != b'RIFF' or header[8:12] != b'WAVE':
        raise ValueError("Не WAV формат")

    num_channels = struct.unpack_from('<H', header, 22)[0]
    sample_rate = struct.unpack_from('<I', header, 24)[0]
    bits_per_sample = struct.unpack_from('<H', header, 34)[0]

    return sample_rate, num_channels, bits_per_sample


def play_tts_realtime(
    text: str,
    voice: str = "jarvis.wav",
    language: str = "ru",
    output_file: str = "result.wav",
) -> None:
    """Отправляет текст в TTS-сервер и проигрывает аудио потоково по мере получения.

    Сервер сам сохраняет result.wav на своей стороне (output_file нужен только
    для запроса к серверу, локально файл не используется).

    :param text: текст для озвучивания
    :param voice: имя голосового профиля на TTS-сервере
    :param language: язык озвучивания
    :param output_file: имя файла, под которым сервер сохранит результат у себя
    """
    params = {
        "text": text.rstrip() + ".",
        "voice": voice,
        "language": language,
        "output_file": output_file
    }

    url = f"{ALLTALK_TTS_URL}/api/tts-generate-streaming?{urlencode(params)}"

    CHUNK_SIZE = 4096

    with requests.get(url, stream=True) as response:
        if response.status_code != 200:
            print(f"Ошибка {response.status_code}: {response.text}")
            return

        raw_buffer = io.BytesIO()
        header_parsed = False
        dtype = None
        stream = None

        try:
            for chunk in response.iter_content(chunk_size=CHUNK_SIZE):
                if not chunk:
                    continue

                raw_buffer.write(chunk)

                if not header_parsed and raw_buffer.tell() >= 44:
                    raw_buffer.seek(0)
                    try:
                        sample_rate, num_channels, bits_per_sample = parse_wav_header(raw_buffer)
                        header_parsed = True
                        leftover = raw_buffer.read()

                        print(f"▶ Воспроизведение | {sample_rate}Hz | {num_channels}ch | {bits_per_sample}bit")

                        dtype = np.int16 if bits_per_sample == 16 else np.int32
                        stream = sd.OutputStream(
                            samplerate=sample_rate,
                            channels=num_channels,
                            dtype=dtype
                        )
                        stream.start()

                        if leftover:
                            audio = np.frombuffer(leftover, dtype=dtype)
                            stream.write(audio)

                        raw_buffer = io.BytesIO() 

                    except Exception as e:
                        print(f"Ошибка парсинга заголовка: {e}")
                        return

                elif header_parsed:
                    audio = np.frombuffer(chunk, dtype=dtype)
                    if len(audio) > 0:
                        stream.write(audio)

        finally:
            if stream:
                stream.stop()
                stream.close()
                print("✓ Готово!")