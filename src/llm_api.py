import os

import httpx


class LLMAPIError(Exception):
    """Ошибка конфигурации или обращения к языковой модели."""


class LLMClient:
    """Клиент OpenAI-совместимого Chat Completions API."""

    def __init__(self, client, base_url, model, api_key):
        self._client = client
        self._base_url = base_url.rstrip("/")
        self._model = model
        self._api_key = api_key

    @classmethod
    def from_env(cls, client):
        settings = {}
        for name in ("LLM_BASE_URL", "LLM_MODEL", "LLM_API_KEY"):
            value = os.getenv(name, "").strip()
            if not value:
                raise LLMAPIError(f"Не задана переменная {name}.")
            settings[name] = value

        try:
            url = httpx.URL(settings["LLM_BASE_URL"])
        except httpx.InvalidURL as error:
            raise LLMAPIError("Некорректный адрес LLM_BASE_URL.") from error
        if url.scheme not in ("http", "https") or not url.host:
            raise LLMAPIError("Некорректный адрес LLM_BASE_URL.")
        key = settings["LLM_API_KEY"]
        if not key.isascii() or any(char.isspace() for char in key):
            raise LLMAPIError("Некорректный формат LLM_API_KEY.")

        return cls(client, settings["LLM_BASE_URL"], settings["LLM_MODEL"], key)

    def ask(self, messages):
        """Отправляет сообщения и возвращает непустой текст ответа."""
        try:
            response = self._client.post(
                f"{self._base_url}/chat/completions",
                headers={"Authorization": f"Bearer {self._api_key}"},
                json={"model": self._model, "messages": messages, "stream": False},
                timeout=60.0,
            )
            response.raise_for_status()
        except httpx.TimeoutException as error:
            raise LLMAPIError("Превышено время ожидания ответа модели.") from error
        except httpx.HTTPStatusError as error:
            status = error.response.status_code
            raise LLMAPIError(f"Ошибка API модели: HTTP {status}.") from error
        except (httpx.RequestError, httpx.InvalidURL) as error:
            raise LLMAPIError("Не удалось связаться с API модели.") from error

        try:
            content = response.json()["choices"][0]["message"]["content"]
        except (ValueError, KeyError, IndexError, TypeError) as error:
            raise LLMAPIError("Некорректный ответ API модели.") from error

        if not isinstance(content, str) or not content.strip():
            raise LLMAPIError("Модель не вернула текстовый ответ.")
        return content.strip()
