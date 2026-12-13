import json
from unittest.mock import Mock

import httpx
import pytest

from chat import SYSTEM_PROMPT, ChatSession
from llm_api import LLMAPIError, LLMClient


def test_context_and_clear():
    requests = []
    answers = iter(["1984 и Мы", "Роман Замятина", "Новый ответ"])

    def handler(request):
        data = json.loads(request.content)
        assert data["model"] == "test-model"
        requests.append(data["messages"])
        return httpx.Response(
            200, json={"choices": [{"message": {"content": next(answers)}}]}
        )

    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        session = ChatSession(
            LLMClient(client, "https://example.test/v1", "test-model", "test-key")
        )
        assert session.ask("Посоветуй книги") == "1984 и Мы"
        assert session.ask("Расскажи о второй") == "Роман Замятина"
        session.clear()
        assert session.ask("Привет") == "Новый ответ"

    system = {"role": "system", "content": SYSTEM_PROMPT}
    first_user = {"role": "user", "content": "Посоветуй книги"}
    assert requests[0] == [system, first_user]
    assert requests[1] == [
        system,
        first_user,
        {"role": "assistant", "content": "1984 и Мы"},
        {"role": "user", "content": "Расскажи о второй"},
    ]
    assert requests[2] == [system, {"role": "user", "content": "Привет"}]


def test_failure_preserves_history():
    requests = []

    def handler(request):
        requests.append(json.loads(request.content)["messages"])
        if len(requests) == 2:
            raise httpx.ReadTimeout("test timeout", request=request)
        return httpx.Response(
            200, json={"choices": [{"message": {"content": "Ответ"}}]}
        )

    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        session = ChatSession(
            LLMClient(client, "https://example.test/v1", "test-model", "test-key")
        )
        session.ask("Первый вопрос")
        with pytest.raises(LLMAPIError):
            session.ask("Неудачный вопрос")
        session.ask("Следующий вопрос")

    assert requests[2] == [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": "Первый вопрос"},
        {"role": "assistant", "content": "Ответ"},
        {"role": "user", "content": "Следующий вопрос"},
    ]


@pytest.mark.parametrize("prompt", ["", "  ", "\t\n"])
def test_empty_prompt(prompt):
    client = Mock()
    session = ChatSession(client)
    with pytest.raises(ValueError, match="пустым"):
        session.ask(prompt)
    client.ask.assert_not_called()
