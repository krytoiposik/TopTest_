"""Optional browser scenarios for the Allure suite. Does not use a live user database."""
import subprocess
import sys
from pathlib import Path
from urllib.parse import urlparse

import allure
import httpx
import pytest
from playwright.sync_api import sync_playwright

from scripts.blog_e2e import scenario, test_site as isolated_site
from tests.test_validation import POST, USER


def seed_feed(url):
    with httpx.Client(base_url=url, trust_env=False) as api:
        api.post("/api/registration", data=USER).raise_for_status()
        login = api.post("/api/login", json={key: USER[key] for key in ("username", "password")})
        login.raise_for_status()
        headers = {"X-Auth-Token": login.json()["token"]}
        for number in range(6):
            post = POST | {"title": f"Начальная запись {number + 1}"}
            api.post("/api/createPost", data=post, headers=headers).raise_for_status()


@allure.suite("Браузерные сценарии")
@pytest.mark.parametrize("width,height", [(1440, 900), (375, 812)])
@allure.title("Блог: пользовательский сценарий в Chromium, {width}×{height}")
def test_blog(width, height):
    with isolated_site() as url, sync_playwright() as pw:
        with allure.step("Подготовить длинную ленту в отдельной тестовой базе для проверки прокрутки"):
            seed_feed(url)
        browser = pw.chromium.launch()
        try:
            page = browser.new_page(viewport={"width": width, "height": height})
            errors = []
            page.on("pageerror", lambda error: errors.append(str(error)))
            with allure.step("Регистрация, вход, публикация, лента, изменение и удаление"):
                scenario(page, url, width)
            with allure.step("Проверить отсутствие необработанных ошибок JavaScript"):
                assert not errors, errors
        finally:
            browser.close()


@allure.suite("Браузерные сценарии")
@allure.title("Swagger UI: семь операций API в Chromium")
def test_swagger():
    with isolated_site() as url, allure.step("Выполнить операции через Swagger UI и проверить ответы"):
        result = subprocess.run(
            [sys.executable, str(Path(__file__).resolve().parents[1] / "scripts" / "swagger_e2e.py"),
             "--port", str(urlparse(url).port), "--browser", "chromium"],
            capture_output=True, text=True, timeout=180, encoding="utf-8", errors="replace",
        )
        allure.attach(result.stdout, name="Методы и коды HTTP", attachment_type=allure.attachment_type.TEXT)
        assert result.returncode == 0, result.stderr
