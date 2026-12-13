from pathlib import Path

import httpx
from dotenv import load_dotenv

from book_api import BookAPIError, search_books
from books import STATUSES, add_book, get_books, update_book_status
from chat import ChatSession
from llm_api import LLMAPIError, LLMClient


def show_help():
    """Показывает список доступных команд."""
    print("\nДоступные команды:")
    print("add - добавить книгу")
    print("list - показать список книг")
    print("status - изменить статус книги")
    print("search - найти книгу в интернете")
    print("chat - общение с литературным помощником")
    print("help - показать помощь")
    print("exit - выйти из программы")


def handle_add():
    """Запрашивает данные и добавляет книгу."""
    title = input("Название книги: ").strip()
    author = input("Автор книги: ").strip()

    if not title or not author:
        print("Ошибка: название и автор не должны быть пустыми.")
        return

    add_book(title, author)
    print("Книга успешно добавлена!")


def handle_list():
    """Показывает все книги."""
    books = get_books()

    if not books:
        print("Список книг пока пуст.")
        return

    print("\nВаш список книг:")
    for index, book in enumerate(books, start=1):
        print(f"{index}. {book['title']} — {book['author']}")
        print(f"   Статус: {book['status']}")


def handle_status():
    """Изменяет статус выбранной книги."""
    books = get_books()

    if not books:
        print("Сначала добавьте книгу.")
        return

    handle_list()

    try:
        book_index = int(input("Введите номер книги: ")) - 1
    except ValueError:
        print("Ошибка: необходимо ввести число.")
        return

    print("\nВыберите новый статус:")
    for index, status in enumerate(STATUSES, start=1):
        print(f"{index}. {status}")

    try:
        status_index = int(input("Введите номер статуса: ")) - 1
    except ValueError:
        print("Ошибка: необходимо ввести число.")
        return

    if status_index < 0 or status_index >= len(STATUSES):
        print("Ошибка: такого статуса нет.")
        return

    if update_book_status(book_index, STATUSES[status_index]):
        print("Статус книги успешно изменён!")
    else:
        print("Ошибка: книги с таким номером нет.")


def handle_search():
    """Ищет книги через внешний API."""
    title = input("Введите название книги: ").strip()

    if not title:
        print("Ошибка: название книги не должно быть пустым.")
        return

    try:
        with httpx.Client(verify=True) as client:
            books = search_books(title, client)

    except (BookAPIError, ValueError) as error:
        print(f"Ошибка: {error}")
        return

    if not books:
        print("Книги не найдены.")
        return

    print("\nРезультаты поиска:")

    for index, book in enumerate(books, start=1):
        year = book["year"]
        if year is None:
            year = "Неизвестен"

        print(f"{index}. {book['title']}")
        print(f"   Автор: {book['author']}")
        print(f"   Год первой публикации: {year}")


def handle_chat():
    """Запускает режим общения с языковой моделью."""
    load_dotenv(Path(__file__).resolve().parents[1] / ".env")

    with httpx.Client(verify=True) as client:
        try:
            llm_client = LLMClient.from_env(client)
        except LLMAPIError as error:
            print(f"Ошибка настройки чата: {error}")
            return

        session = ChatSession(llm_client)

        print("Чат запущен. Введите /clear для очистки истории или /exit для выхода.")

        while True:
            prompt = input("Вы: ").strip()

            if prompt == "/exit":
                print("Выход из режима чата.")
                break

            if prompt == "/clear":
                session.clear()
                print("История чата очищена.")
                continue

            if not prompt:
                print("Сообщение не должно быть пустым.")
                continue

            if prompt.startswith("/"):
                print("Неизвестная команда чата.")
                continue

            try:
                answer = session.ask(prompt)
                print(f"Ассистент: {answer}")
            except LLMAPIError as error:
                print(f"Ошибка: {error}")
