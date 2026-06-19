from loguru import logger
from listener import wake_word, listen_user_ask
from chat_llm import chat_llm_func
from speaker import play_tts_realtime


def main() -> None:
    """Основной цикл ассистента: слушает wake word, распознаёт команду, отвечает."""
    logger.info("JARVIS запущен и готов к работе")

    while True:
        try:
            wake_word()
            user_query = listen_user_ask()

            if not user_query:
                logger.warning("Пустой запрос — пропускаю")
                continue

            chat_llm_func(user_query, play_tts_realtime)

        except KeyboardInterrupt:
            logger.info("Завершение по Ctrl+C")
            break

        except Exception as e:
            logger.exception(f"Ошибка в основном цикле: {e}")
            continue


if __name__ == "__main__":
    main()