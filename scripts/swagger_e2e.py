import argparse
import json
from pathlib import Path
from secrets import randbelow
from urllib.parse import urlparse

from playwright.sync_api import sync_playwright

parser = argparse.ArgumentParser(description="Сквозная проверка API из Swagger UI")
parser.add_argument("--port", type=int, default=8000)
parser.add_argument("--browser", choices=["chrome", "msedge", "chromium"], default="chrome")
args = parser.parse_args()
with sync_playwright() as pw:
    browser = pw.chromium.launch(channel=args.browser if args.browser != "chromium" else None)
    page = browser.new_page()
    page.set_default_timeout(15000)
    page.goto(f"http://127.0.0.1:{args.port}/docs")
    page.locator(".opblock").first.wait_for()
    assert page.locator(".opblock").count() == 7

    def open_block(op):
        block = page.locator(f'.opblock[id$="-{op}"]')
        block.locator(".opblock-summary").click()
        toggle = block.locator(".try-out__btn")
        if toggle.inner_text().strip() == "Try it out":
            toggle.click()
        return block

    def execute(block, method, code=200):
        with page.expect_response(lambda r: r.request.method == method and "/api/" in r.url) as x:
            block.locator("button.execute").click()
        resp = x.value
        print(method, urlparse(resp.url).path, resp.status, flush=True)
        assert resp.status == code, (resp.url, resp.status)
        block.locator(".opblock-summary").click()
        if code != 204:
            return resp.json()

    username = "demo" + str(randbelow(10**9))
    reg = open_block("registerUser")
    reg.get_by_placeholder("username").fill(username)
    reg.get_by_placeholder("phone").fill("+79" + str(randbelow(10**9)).zfill(9))
    user = execute(reg, "POST")["item"]
    login = open_block("loginUser")
    login.locator("textarea").fill(json.dumps({"username": username, "password": "Demo123!"}))
    token = execute(login, "POST")["token"]
    page.locator(".auth-wrapper .authorize").click()
    page.locator(".dialog-ux input").fill(token)
    page.locator(".dialog-ux button.authorize").click()
    page.locator(".dialog-ux button.btn-done").click()
    create = open_block("createPost")
    create.locator("input[type=file]").set_input_files(Path(__file__).resolve().parents[1] / "docs" / "TopTest.png")
    item = execute(create, "POST")["item"]
    assert item["mainImage"] and item["authorId"] == user["id"]
    assert page.request.get(item["mainImage"]["cdnUrl"]).status == 200
    assert item in execute(open_block("listPosts"), "GET")
    viewer = page.request.get(f"http://127.0.0.1:{args.port}/database")
    if viewer.ok:
        assert item["title"] in viewer.text()

    def by_id(op):
        block = open_block(op)
        block.locator('input[placeholder*="post_id"]').fill(str(item["id"]))
        return block

    assert execute(by_id("getPost"), "GET") == item
    patch = by_id("updatePost")
    patch.get_by_placeholder("title").fill("Изменено")
    for key in ("content", "description"):
        row = patch.get_by_placeholder(key, exact=True).locator("xpath=ancestor::tr[1]")
        box = row.locator('input[type="checkbox"]')
        if box.count():
            box.first.uncheck()
    edited = execute(patch, "PATCH")
    assert edited == item | {"title": "Изменено"}
    if viewer.ok:
        assert edited["title"] in page.request.get(viewer.url).text()
    execute(by_id("deletePost"), "DELETE", 204)
    execute(by_id("getPost"), "GET", 404)
    browser.close()
