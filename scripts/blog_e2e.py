import os
import socket
import tempfile
import threading
import time
from contextlib import contextmanager
from pathlib import Path

import uvicorn
from playwright.sync_api import expect, sync_playwright

from app.database import ROOT
from app.local_db import local_database
from app.main import create_app


@contextmanager
def test_site():
    with tempfile.TemporaryDirectory(prefix="toptest-") as directory, socket.socket() as http:
        http.bind(("127.0.0.1", 0))
        with socket.socket() as db:
            db.bind(("127.0.0.1", 0))
            port = db.getsockname()[1]
        folder = Path(directory)
        with local_database(folder, port) as dsn:
            app = create_app(dsn, folder / "uploads")
            server = uvicorn.Server(uvicorn.Config(app, log_level="warning"))
            thread = threading.Thread(target=server.run, kwargs={"sockets": [http]}, daemon=True)
            thread.start()
            try:
                deadline = time.monotonic() + 30
                while not server.started:
                    if not thread.is_alive() or time.monotonic() > deadline:
                        raise RuntimeError("Не удалось запустить тестовый сервер")
                    time.sleep(0.05)
                yield f"http://127.0.0.1:{http.getsockname()[1]}"
            finally:
                server.should_exit = True
                thread.join(timeout=10)


def scenario(page, url, width):
    name = f"author{width}"
    title = f"Первый пост {width}"
    text = "Публикация из браузера сохранилась в PostgreSQL."
    page.goto(url)
    expect(page.get_by_role("heading", name="Создать аккаунт")).to_be_visible()
    for field, value in {
        "firstName": "Анна", "lastName": "Иванова", "username": name,
        "phone": f"+7{width:010d}", "birthDay": "2000-05-15", "password": "Demo123!"
    }.items():
        page.locator(f'input[name="{field}"]').fill(value)
    page.get_by_role("button", name="Создать аккаунт").click()
    expect(page.get_by_role("status").filter(has_text="Аккаунт успешно создан")).to_contain_text(name)
    page.get_by_role("button", name="Выйти").click()
    page.locator('[name="username"]').fill(name)
    password = page.locator('[name="password"]')
    password.fill("Wrong123!")
    login = page.get_by_role("button", name="Войти")
    login.click()
    expect(page.get_by_text("Неверный логин или пароль")).to_be_visible()
    password.fill("Demo123!")
    login.click()
    page.get_by_role("link", name="Создать публикацию").click()
    page.locator('[name="title"]').fill(title)
    page.locator('[name="description"]').fill("Проверка блога")
    page.locator('[name="content"]').fill(text)
    page.locator('input[type="file"]').set_input_files(ROOT / "docs" / "TopTest.png")
    expect(page.locator("img.thumb")).to_be_visible()
    page.get_by_role("button", name="Опубликовать").click()
    expect(page.locator("article h2")).to_have_text(title)
    page.get_by_role("link", name="Смотреть другие публикации").click()
    expect(page.locator(".post h2").first).to_have_text(title)
    page.reload()
    page.locator(".post").filter(has_text=title).click()
    expect(page.locator("article .story p")).to_have_text(text)
    expect(page.locator("article img.cover")).to_have_js_property("complete", True)
    assert page.locator("article img.cover").evaluate("img => img.naturalWidth > 0")
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")


def main():
    with test_site() as url, sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv("TOPTEST_CHROMIUM"))
        try:
            for width, height in [(1440, 900), (375, 812)]:
                page = browser.new_page(viewport={"width": width, "height": height})
                errors = []
                page.on("pageerror", lambda error: errors.append(str(error)))
                try:
                    scenario(page, url, width)
                    assert not errors, errors
                    print(f"PASS TopTest {width}x{height}")
                finally:
                    page.close()
        finally:
            browser.close()


if __name__ == "__main__":
    main()
