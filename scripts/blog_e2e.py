import base64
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


def check_password_toggle(page, requests):
    field = page.locator('input[name="password"]')
    show = page.get_by_role("button", name="Показать пароль")
    original = field.input_value()
    count = len(requests)
    expect(field).to_have_attribute("type", "password")
    expect(show).to_have_attribute("type", "button")
    expect(show).to_have_attribute("aria-controls", "password")
    field.focus()
    page.keyboard.press("Tab")
    expect(show).to_be_focused()
    page.keyboard.press("Space")
    expect(field).to_have_attribute("type", "text")
    expect(field).to_have_value(original)
    hide = page.get_by_role("button", name="Скрыть пароль")
    expect(hide).to_be_focused()
    hide.click()
    expect(field).to_have_attribute("type", "password")
    expect(field).to_have_value(original)
    assert len(requests) == count


def scenario(page, url, width):
    name = f"author{width}"
    title = f"Первый пост {width}"
    text = "Публикация из браузера сохранилась в PostgreSQL."
    page.set_default_timeout(10000)
    requests = []
    page.on("request", lambda r: requests.append(r.url) if "/api/" in r.url else None)
    page.clock.install()
    page.goto(url)
    expect(page.get_by_role("heading", name="Создать аккаунт")).to_be_visible()
    register = page.get_by_role("button", name="Создать аккаунт")
    image = page.locator('input[type="file"]')
    register.click()
    expect(page.get_by_text("Это значение не должно быть пустым")).to_have_count(6)
    assert not requests

    def fill_account(username, number):
        for field, value in {
            "firstName": "Алёна", "lastName": "Ёлкина", "username": username,
            "phone": f"+7{number:010d}", "birthDay": "2000-05-15", "password": "Demo123!"
        }.items():
            page.locator(f'input[name="{field}"]').fill(value)

    fill_account(name, width)
    first_name = page.locator('[name="firstName"]')
    surname = page.locator('[name="lastName"]')
    password = page.locator('[name="password"]')
    first_name.fill("Ёл")
    surname.fill("ё" * 21)
    password.fill("Abcdefghi123!")
    check_password_toggle(page, requests)
    register.click()
    expect(page.get_by_text("Значение не должно быть менее 3 и более 20 символов")).to_have_count(2)
    expect(page.get_by_text("Пароль от 8 до 12 символов", exact=False)).to_be_visible()
    assert not requests
    fill_account(name, width)
    check_password_toggle(page, requests)
    with page.expect_response("**/api/registration") as response:
        register.click()
    assert response.value.json()["item"]["id"] > 0
    expect(page.get_by_role("status").filter(has_text="Аккаунт успешно создан")).to_contain_text(name)
    notice = page.locator(".successNotice")
    expect(notice).to_have_css("position", "fixed")
    box = notice.bounding_box()
    viewport = page.viewport_size
    assert box["width"] <= min(340, viewport["width"] - 24)
    assert box["height"] < 160
    assert 0 <= viewport["width"] - box["x"] - box["width"] <= 24
    assert 0 <= viewport["height"] - box["y"] - box["height"] <= 24
    if width == 375:
        page.evaluate("window.scrollTo(0, document.documentElement.scrollHeight)")
        publish_box = page.get_by_role("button", name="Опубликовать").bounding_box()
        assert publish_box["y"] + publish_box["height"] <= notice.bounding_box()["y"]
    page.locator('[name="title"]').click()
    expect(page.locator('[name="title"]')).to_be_focused()
    count = len(requests)
    page.clock.fast_forward(12000)
    page.get_by_role("button", name="Показать данные для входа").click()
    expect(page.locator(".credentials")).to_contain_text("Demo123!")
    expect(page.locator(".credentials")).to_contain_text(name)
    page.clock.fast_forward(4000)
    expect(page.locator(".credentials")).to_be_visible()
    page.clock.fast_forward(12000)
    expect(notice).to_have_count(0)
    expect(page.locator(".credentials, .key")).to_have_count(0)
    assert "Demo123!" not in page.locator("body").inner_text()
    assert len(requests) == count
    assert page.evaluate("!JSON.stringify([localStorage,sessionStorage]).includes('Demo123!')")
    page.reload()
    expect(page).to_have_url(url + "/blog")
    expect(page.locator(".successNotice, .key")).to_have_count(0)
    page.get_by_role("button", name="Выйти").click()
    expect(page.locator(".credentials")).to_have_count(0)
    page.goto(url + "/registration")
    fill_account(name, width)
    register.click()
    expect(page.locator("label b").filter(has_text="не является уникальным")).to_have_count(2)
    fill_account(name + "pic", width + 1)
    image.set_input_files(ROOT / "docs" / "TopTest.png")
    expect(page.locator("img.thumb")).to_be_visible()
    register.click()
    expect(page.locator(".successNotice")).to_contain_text(name + "pic")
    page.get_by_role("button", name="Показать данные для входа").click()
    expect(page.locator(".credentials")).to_be_visible()
    page.get_by_role("button", name="Закрыть уведомление").click()
    expect(page.locator(".successNotice, .key, .credentials")).to_have_count(0)
    expect(page.locator('[name="title"]')).to_be_visible()
    page.get_by_role("button", name="Выйти").click()
    page.goto(url + "/registration")
    fill_account(name + "auto", width + 2)
    register.click()
    expect(page.get_by_role("status").filter(has_text="Аккаунт успешно создан")).to_contain_text(name + "auto")
    page.clock.fast_forward(16000)
    expect(page.locator(".successNotice, .key, .credentials")).to_have_count(0)
    expect(page.locator('[name="title"]')).to_be_visible()
    page.get_by_role("button", name="Выйти").click()
    page.goto(url + "/login")
    login = page.get_by_role("button", name="Войти")
    count = len(requests)
    assert login.bounding_box()["y"] + login.bounding_box()["height"] <= page.viewport_size["height"]
    login.click()
    expect(page.get_by_text("Поле не может быть пустым")).to_have_count(2)
    username = page.locator('[name="username"]')
    password = page.locator('[name="password"]')
    for invalid, message in [("ab", "не менее 3"), ("abc!", "без спецсимволов"), ("x"*21, "не более 20")]:
        username.fill(invalid)
        login.click()
        expect(page.get_by_text(message)).to_be_visible()
    assert len(requests) == count
    username.fill(name)
    password.fill("Wrong123!")
    page.route("**/api/login", lambda route: route.fulfill(status=500, body="{}"), times=1)
    login.click()
    expect(page.get_by_text("Ошибка. Попробуйте еще раз позже")).to_be_visible()
    login = page.get_by_role("button", name="Войти")
    login.click()
    expect(page.get_by_text("Проверьте логин и пароль")).to_be_visible()
    password.fill("Demo123!")
    check_password_toggle(page, requests)
    login.click()
    page.get_by_role("link", name="Создать публикацию").click()
    publish = page.get_by_role("button", name="Опубликовать")
    publish.click()
    expect(page.get_by_text("Невозможно создать пустой пост")).to_be_visible()
    for field, limit in [("title", 40), ("description", 100), ("content", 1000)]:
        control = page.locator(f'[name="{field}"]')
        control.fill("a" * limit)
        control.press("End")
        control.press("b")
        expect(page.get_by_text(f"{limit} символов максимум", exact=True)).to_be_visible()
        expect(control).to_have_value("a" * limit)
        control.fill("")
        control.evaluate("""(el, n) => {
          const clipboardData=new DataTransfer()
          clipboardData.setData('text/plain', 'b'.repeat(n+1))
          el.dispatchEvent(new ClipboardEvent('paste',{clipboardData,bubbles:true,cancelable:true}))
        }""", limit)
        expect(control).to_have_value("b" * limit)
    image.set_input_files({"name": "test.webp", "mimeType": "image/webp", "buffer": b"test"})
    expect(page.get_by_text("Только jpg, jpeg, png")).to_be_visible()
    image.set_input_files({"name": "test.png", "mimeType": "image/png", "buffer": bytes(2097153)})
    expect(page.get_by_text("Максимальный размер 2 МБ")).to_be_visible()
    page.locator('[name="title"]').fill(title)
    page.locator('[name="description"]').fill("Проверка блога")
    page.locator('[name="content"]').fill(text)
    page.locator('input[type="file"]').set_input_files(ROOT / "docs" / "TopTest.png")
    expect(page.locator("img.thumb")).to_be_visible()
    page.get_by_role("button", name="Опубликовать").click()
    expect(page.locator("article h2")).to_have_text(title)
    detail_url = page.url
    assert "/posts/" in detail_url
    page.get_by_role("link", name="Смотреть другие публикации").click()
    expect(page.locator(".post h2").first).to_have_text(title)
    page.reload()
    page.locator(".post").filter(has_text=title).click()
    expect(page.locator("article .story p")).to_have_text(text)
    expect(page.locator("article img.cover")).to_have_js_property("complete", True)
    assert page.locator("article img.cover").evaluate("img => img.naturalWidth > 0")
    page.goto(detail_url)
    expect(page.locator("article .story p")).to_have_text(text)
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    for number in range(3):
        page.goto(url + "/blog")
        page.get_by_role("link", name="Создать публикацию").click()
        page.locator('[name="title"]').fill(f"Заметка {number}")
        page.locator('[name="description"]').fill("Краткое описание")
        page.locator('[name="content"]').fill("я" * 1000)
        if number == 1:
            page.locator(".upload").evaluate("""(el, data) => {
              const transfer = new DataTransfer()
              transfer.items.add(new File([Uint8Array.from(atob(data), c => c.charCodeAt(0))], "drop.png", {type:"image/png"}))
              el.dispatchEvent(new DragEvent("drop", {dataTransfer:transfer, bubbles:true}))
            }""", base64.b64encode((ROOT / "docs" / "TopTest.png").read_bytes()).decode())
            expect(page.locator("img.thumb")).to_be_visible()
        publish.click()
        expect(page.locator("article h2")).to_have_text(f"Заметка {number}")
        if number == 1:
            expect(page.locator("article img.cover")).to_be_visible()
        else:
            expect(page.get_by_text("Без фотографии")).to_be_visible()
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    page.goto(url + "/blog")
    expect(page.locator(".post h2").first).to_have_text("Заметка 2")
    if width == 375:
        assert page.locator(".grid").evaluate("el => getComputedStyle(el).gridTemplateColumns.split(' ').length") == 1
        page.get_by_role("button", name="В две колонки").click()
    assert page.locator(".grid").evaluate("el => getComputedStyle(el).gridTemplateColumns.split(' ').length") == 2
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    assert page.evaluate("document.documentElement.scrollHeight > innerHeight")
    for post in (page.locator(".post").first, page.locator(".post").last):
        target = post.get_attribute("href")
        expected = post.locator("h2").inner_text()
        post.click()
        expect(page).to_have_url(url + target)
        expect(page.locator("article h2")).to_have_text(expected)
        page.goto(url + "/blog")
    page.goto(detail_url)
    page.get_by_role("button", name="Развернуть изображение").click()
    expect(page.get_by_role("dialog")).to_be_visible()
    page.get_by_role("button", name="1:1").click()
    expect(page.locator("#viewer output")).to_have_text("100%")
    page.keyboard.press("Escape")
    page.get_by_role("link", name="Изменить").click()
    page.locator('[name="title"]').fill("Обновлённая запись")
    page.get_by_label("Удалить фото").check()
    page.get_by_role("button", name="Сохранить").click()
    expect(page.locator("article h2")).to_have_text("Обновлённая запись")
    page.reload()
    expect(page.get_by_text("Без фотографии")).to_be_visible()
    page.once("dialog", lambda dialog: dialog.accept())
    page.get_by_role("button", name="Удалить").click()
    expect(page.locator(".grid")).to_be_visible()
    expect(page.get_by_text("Обновлённая запись")).to_have_count(0)
    page.goto(detail_url)
    expect(page.get_by_text("Такого поста не существует", exact=False)).to_be_visible()
    page.goto(url + "/posts/999999")
    expect(page.get_by_text("Такого поста не существует", exact=False)).to_be_visible()
    page.evaluate("sessionStorage.setItem('user', JSON.stringify({username:'test', token:'expired'}))")
    page.goto(detail_url)
    expect(page.get_by_text("Сеанс завершён. Войдите снова.")).to_be_visible()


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
