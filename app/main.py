import json
import os
import re
from contextlib import asynccontextmanager

import yaml
from fastapi import Depends, FastAPI, Request, Response
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from starlette.concurrency import run_in_threadpool
from starlette.exceptions import HTTPException
from starlette.middleware.trustedhost import TrustedHostMiddleware
from swagger_ui_bundle import swagger_ui_path

from . import auth, feed, posts, registration
from .database import ROOT, connect, migrate
from .errors import ApiError, field, invalid
from .images import MAX_SIZE

SPEC = ROOT / "openapi.yaml"


def user(request: Request):
    return auth.authenticate(request.app.state.url, request.headers.get("X-Auth-Token"))


def media_url(request):
    return str(request.base_url) + "media/"


def parse_id(value):
    if not re.fullmatch(r"-?[0-9]{1,10}", value):
        raise ApiError(400, "ID поста должен быть целым числом")
    return int(value)


async def form_call(request, action, *args):
    try:
        async with request.form(max_files=1, max_fields=12, max_part_size=16384) as form:
            if len(form) != len(form.multi_items()):
                raise ApiError(400, "Поле передано несколько раз")
            return await run_in_threadpool(action, *args, form)
    except HTTPException as exc:
        raise ApiError(400, "Проверьте поля и вложения") from exc


class RequestLimit:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or scope["method"] not in ("POST", "PATCH"):
            return await self.app(scope, receive, send)
        remaining = 16384 if scope["path"] == "/api/login" else MAX_SIZE + 65536

        async def limited():
            nonlocal remaining
            event = await receive()
            remaining -= len(event.get("body", b""))
            if remaining < 0:
                raise ApiError(400, "Слишком большой запрос")
            return event

        await self.app(scope, limited, send)


def create_app(url, folder, *, port=None):
    @asynccontextmanager
    async def startup(app):
        folder.mkdir(parents=True, exist_ok=True)
        migrate(url)
        yield

    app = FastAPI(title="TopTest API", docs_url=None, redoc_url=None,
                  openapi_url=None, lifespan=startup)
    app.state.url = url
    app.mount("/ui", StaticFiles(directory=ROOT / "frontend", html=True), name="frontend")
    app.add_middleware(RequestLimit)
    hosts = ["localhost", "127.0.0.1", "testserver"]
    space = os.getenv("CODESPACE_NAME", "")
    domain = os.getenv("GITHUB_CODESPACES_PORT_FORWARDING_DOMAIN", "app.github.dev")
    if port and re.fullmatch(r"[a-z0-9-]+", space) and re.fullmatch(r"[a-z0-9.-]+", domain):
        hosts.append(f"{space}-{port}.{domain}")
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=hosts)
    spec = yaml.safe_load(SPEC.read_text(encoding="utf-8"))
    app.openapi = lambda: spec

    @app.exception_handler(ApiError)
    async def api_error(request, exc):
        if request.url.path == "/api/registration" and isinstance(exc.body["message"], str):
            exc = invalid([field("image", exc.body["message"])])
        return JSONResponse(exc.body, status_code=exc.status)

    @app.get("/")
    def home():
        return RedirectResponse("/ui/")

    @app.get("/registration")
    @app.get("/login")
    @app.get("/blog")
    @app.get("/posts/{post_id:int}")
    def frontend():
        return FileResponse(ROOT / "frontend" / "index.html")

    @app.get("/docs")
    def docs():
        return HTMLResponse("""<!doctype html><html lang="ru"><head>
        <meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
        <title>TopTest API</title><link rel="stylesheet" href="/assets/swagger-ui.css"></head>
        <body><div id="swagger-ui"></div>
        <script src="/assets/swagger-ui-bundle.js"></script>
        <script>SwaggerUIBundle({url:'/openapi.json',dom_id:'#swagger-ui',deepLinking:true,
        validatorUrl:null,displayRequestDuration:true,defaultModelsExpandDepth:-1})</script>
        </body></html>""")

    @app.get("/assets/{name}")
    def assets(name: str):
        if name not in ("swagger-ui.css", "swagger-ui-bundle.js"):
            raise HTTPException(404)
        return FileResponse(swagger_ui_path / name)

    @app.get("/openapi.yaml")
    def yaml_file():
        return FileResponse(SPEC, media_type="application/yaml")

    @app.get("/openapi.json")
    def openapi():
        return spec

    @app.get("/health")
    def health():
        with connect(url) as db:
            db.execute("SELECT 1 FROM users LIMIT 1")
        return {"status": "ok", "database": "postgresql"}

    @app.get("/media/{filename}")
    def media(filename: str):
        if not re.fullmatch(r"[a-f0-9]{32}\.(jpeg|jpg|png)", filename):
            raise HTTPException(404)
        with connect(url) as db:
            row = db.execute("SELECT mime_type FROM images WHERE file_path=%s", (filename,)).fetchone()
        if not row or not (folder / filename).is_file():
            raise HTTPException(404)
        return FileResponse(folder / filename, media_type=row["mime_type"],
                            headers={"X-Content-Type-Options": "nosniff"})

    @app.post("/api/registration")
    async def register(request: Request):
        return await form_call(request, registration.register, url, folder)

    @app.post("/api/login")
    async def login(request: Request):
        try:
            body = await request.json()
        except (json.JSONDecodeError, UnicodeDecodeError, RecursionError):
            body = None
        return await run_in_threadpool(auth.login, url, body if isinstance(body, dict) else {})

    @app.post("/api/createPost")
    async def create(request: Request, author: int = Depends(user)):
        return await form_call(request, posts.create, url, media_url(request), folder, author)

    @app.get("/api/posts")
    def list_posts(request: Request):
        return feed.feed(url, media_url(request))

    @app.get("/api/posts/{post_id}")
    def get(post_id: str, request: Request, author: int = Depends(user)):
        with connect(url) as db:
            return feed.get_post(db, parse_id(post_id), media_url(request))

    @app.patch("/api/posts/{post_id}")
    async def update(post_id: str, request: Request, author: int = Depends(user)):
        return await form_call(request, posts.update, url, media_url(request), folder, author, parse_id(post_id))

    @app.delete("/api/posts/{post_id}", status_code=204)
    def delete(post_id: str, author: int = Depends(user)):
        posts.delete(url, folder, author, parse_id(post_id))
        return Response(status_code=204)

    return app
