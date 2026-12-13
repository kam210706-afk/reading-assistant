import httpx
import pytest

from book_api import BookAPIError, search_books


def test_search_books_success():
    def handler(request):
        assert request.method == "GET"
        assert request.url.scheme == "https"
        assert request.url.host == "openlibrary.org"
        assert request.url.path == "/search.json"

        assert dict(request.url.params) == {
            "title": "The Hobbit",
            "limit": "5",
            "fields": "title,author_name,first_publish_year",
        }

        return httpx.Response(
            200,
            json={
                "docs": [
                    {
                        "title": "The Hobbit",
                        "author_name": ["J. R. R. Tolkien"],
                        "first_publish_year": 1937,
                    }
                ]
            },
        )

    transport = httpx.MockTransport(handler)

    with httpx.Client(transport=transport) as client:
        result = search_books("The Hobbit", client)

    assert result == [
        {
            "title": "The Hobbit",
            "author": "J. R. R. Tolkien",
            "year": 1937,
        }
    ]


def test_search_books_timeout():
    def handler(request):
        raise httpx.ReadTimeout("Timeout", request=request)

    with (
        httpx.Client(transport=httpx.MockTransport(handler)) as client,
        pytest.raises(BookAPIError, match="вовремя"),
    ):
        search_books("The Hobbit", client)


def test_search_books_network_error():
    def handler(request):
        raise httpx.ConnectError("Connection failed", request=request)

    with (
        httpx.Client(transport=httpx.MockTransport(handler)) as client,
        pytest.raises(BookAPIError, match="подключиться"),
    ):
        search_books("The Hobbit", client)


@pytest.mark.parametrize("status", [404, 429, 500])
def test_search_books_http_error(status):
    def handler(request):
        return httpx.Response(status, text="Error")

    with (
        httpx.Client(transport=httpx.MockTransport(handler)) as client,
        pytest.raises(BookAPIError, match=str(status)),
    ):
        search_books("The Hobbit", client)


def test_search_books_invalid_json():
    def handler(request):
        return httpx.Response(200, text="Not JSON")

    with (
        httpx.Client(transport=httpx.MockTransport(handler)) as client,
        pytest.raises(BookAPIError, match="некорректные данные"),
    ):
        search_books("The Hobbit", client)


@pytest.mark.parametrize(
    "data",
    [
        {},
        {"docs": None},
        {"docs": {}},
        {"docs": [{}]},
        {"docs": [None]},
        {"docs": [{"title": 123}]},
        {"docs": [{"title": " "}]},
        {"docs": [{"title": "Book", "author_name": 123}]},
        {"docs": [{"title": "Book", "author_name": [123]}]},
        {"docs": [{"title": "Book", "first_publish_year": "1937"}]},
    ],
)
def test_search_books_invalid_data(data):
    def handler(request):
        return httpx.Response(200, json=data)

    with (
        httpx.Client(transport=httpx.MockTransport(handler)) as client,
        pytest.raises(BookAPIError, match="некорректные данные"),
    ):
        search_books("The Hobbit", client)


def test_search_books_not_found():
    def handler(request):
        return httpx.Response(200, json={"docs": []})

    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        assert search_books("Unknown book", client) == []


@pytest.mark.parametrize("title", ["", "   "])
def test_search_books_empty_title(title):
    def handler(request):
        pytest.fail("Запрос не должен отправляться")

    with (
        httpx.Client(transport=httpx.MockTransport(handler)) as client,
        pytest.raises(ValueError, match="пустым"),
    ):
        search_books(title, client)


def test_search_books_optional_fields():
    def handler(request):
        return httpx.Response(
            200,
            json={"docs": [{"title": "Unknown book"}]},
        )

    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        assert search_books("Unknown book", client) == [
            {
                "title": "Unknown book",
                "author": "Неизвестен",
                "year": None,
            }
        ]
