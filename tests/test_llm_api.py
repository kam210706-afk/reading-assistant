import json

import httpx
import pytest

from llm_api import LLMAPIError, LLMClient


@pytest.fixture
def settings(monkeypatch):
    values = {
        "LLM_BASE_URL": "https://example.test/v1/",
        "LLM_MODEL": "test-model",
        "LLM_API_KEY": "test-key",
    }
    for name, value in values.items():
        monkeypatch.setenv(name, value)
    return values


def test_ask(settings):
    messages = [{"role": "user", "content": "Привет"}]

    def handler(request):
        assert request.method == "POST"
        assert str(request.url) == "https://example.test/v1/chat/completions"
        assert request.headers["Authorization"] == "Bearer test-key"
        assert request.extensions["timeout"]["read"] == 60.0
        assert json.loads(request.content) == {
            "model": "test-model",
            "messages": messages,
            "stream": False,
        }
        return httpx.Response(
            200, json={"choices": [{"message": {"content": " Ответ "}}]}
        )

    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        assert LLMClient.from_env(client).ask(messages) == "Ответ"


@pytest.mark.parametrize("name", ["LLM_BASE_URL", "LLM_MODEL", "LLM_API_KEY"])
def test_missing_settings(settings, monkeypatch, name):
    monkeypatch.delenv(name)
    with (
        httpx.Client(
            transport=httpx.MockTransport(lambda r: pytest.fail("Запрос"))
        ) as client,
        pytest.raises(LLMAPIError, match=name),
    ):
        LLMClient.from_env(client)


@pytest.mark.parametrize(
    "name,value",
    [
        ("LLM_BASE_URL", "not-a-url"),
        ("LLM_BASE_URL", "http://example.test:abc"),
        ("LLM_API_KEY", "invalid key"),
        ("LLM_API_KEY", "ключ"),
    ],
)
def test_invalid_settings(settings, monkeypatch, name, value):
    monkeypatch.setenv(name, value)
    with (
        httpx.Client(
            transport=httpx.MockTransport(lambda r: pytest.fail("Запрос"))
        ) as client,
        pytest.raises(LLMAPIError, match=name),
    ):
        LLMClient.from_env(client)


@pytest.mark.parametrize(
    "error_type,expected",
    [(httpx.ReadTimeout, "время ожидания"), (httpx.ConnectError, "связаться")],
)
def test_network_errors(settings, error_type, expected):
    def handler(request):
        raise error_type("test error", request=request)

    with (
        httpx.Client(transport=httpx.MockTransport(handler)) as client,
        pytest.raises(LLMAPIError, match=expected),
    ):
        LLMClient.from_env(client).ask([])


@pytest.mark.parametrize("status", [401, 429, 500])
def test_http_errors(settings, status):
    def handler(request):
        return httpx.Response(status)

    with (
        httpx.Client(transport=httpx.MockTransport(handler)) as client,
        pytest.raises(LLMAPIError, match=str(status)),
    ):
        LLMClient.from_env(client).ask([])


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"choices": []},
        {"choices": None},
        {"choices": [{"message": {}}]},
        {"choices": [{"message": {"content": None}}]},
        {"choices": [{"message": {"content": ""}}]},
        {"choices": [{"message": {"content": "  "}}]},
        {"choices": [{"message": {"content": 123}}]},
    ],
)
def test_invalid_response(settings, payload):
    def handler(request):
        return httpx.Response(200, json=payload)

    with (
        httpx.Client(transport=httpx.MockTransport(handler)) as client,
        pytest.raises(LLMAPIError),
    ):
        LLMClient.from_env(client).ask([])


def test_invalid_json(settings):
    def handler(request):
        return httpx.Response(200, text="not json")

    with (
        httpx.Client(transport=httpx.MockTransport(handler)) as client,
        pytest.raises(LLMAPIError, match="Некорректный ответ"),
    ):
        LLMClient.from_env(client).ask([])
