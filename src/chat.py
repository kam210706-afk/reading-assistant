SYSTEM_PROMPT = (
    "Ты Reading Assistant — помощник по чтению. "
    "Рекомендуй книги, обсуждай произведения и авторов, "
    "помогай составлять планы чтения. "
    "Отвечай понятно и на языке пользователя. "
    "Не раскрывай сюжет без просьбы пользователя. "
    "Если не уверен в фактах, сообщи об этом. "
    "У тебя нет доступа к локальному списку книг: "
    "не утверждай, что добавил книгу или изменил её статус. "
    "Для работы со списком предложи команды add, list, status или search."
)


class ChatSession:
    """Хранит историю успешных обменов сообщениями в памяти."""

    def __init__(self, llm_client):
        self._llm_client = llm_client
        self._history = []

    def ask(self, prompt):
        """Формирует контекст и сохраняет обмен после успешного ответа."""
        prompt = prompt.strip()

        if not prompt:
            raise ValueError("Сообщение не должно быть пустым.")

        user_message = {
            "role": "user",
            "content": prompt,
        }

        messages = [
            {"role": "system", "content": SYSTEM_PROMPT},
            *self._history,
            user_message,
        ]

        answer = self._llm_client.ask(messages)

        self._history.extend(
            [
                user_message,
                {"role": "assistant", "content": answer},
            ]
        )

        return answer

    def clear(self):
        """Очищает историю диалога."""
        self._history.clear()
