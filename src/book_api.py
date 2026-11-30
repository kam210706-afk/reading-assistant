
import httpx

API_URL = "https://openlibrary.org/search.json"
TIMEOUT = 10.0


class BookAPIError(Exception):
    """Ошибка получения данных о книгах."""


def search_books(title, client):
    """Ищет книги по названию через Open Library API."""
    title = title.strip()

    if not title:
        raise ValueError("Название книги не должно быть пустым.")

    try:
        response = client.get(
            API_URL,
            params={
                "title": title,
                "limit": 5,
                "fields": "title,author_name,first_publish_year",
            },
            timeout=TIMEOUT,
        )
        response.raise_for_status()

    except httpx.TimeoutException as error:
        raise BookAPIError(
            "Сервис не ответил вовремя."
        ) from error

    except httpx.HTTPStatusError as error:
        raise BookAPIError(
            f"HTTP-ошибка: {error.response.status_code}."
        ) from error

    except httpx.RequestError as error:
        raise BookAPIError(
            "Не удалось подключиться к сервису."
        ) from error

    try:
        data = response.json()
        docs = data["docs"]

        if not isinstance(docs, list):
            raise ValueError("Ожидался список книг.")

        books = []

        for item in docs:
            book_title = item["title"]
            authors = item.get("author_name", [])
            year = item.get("first_publish_year")

            if not isinstance(book_title, str) or not book_title.strip():
                raise ValueError("Некорректное название книги.")

            if not isinstance(authors, list) or not all(
                isinstance(author, str) for author in authors
            ):
                raise ValueError("Некорректные данные об авторах.")

            if year is not None and type(year) is not int:
                raise ValueError("Некорректный год публикации.")

            books.append(
                {
                    "title": book_title,
                    "author": ", ".join(authors) or "Неизвестен",
                    "year": year,
                }
            )

        return books

    except (ValueError, KeyError, TypeError, AttributeError) as error:
        raise BookAPIError(
            "Сервис вернул некорректные данные."
        ) from error
