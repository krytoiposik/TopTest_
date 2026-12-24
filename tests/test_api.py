from io import BytesIO
from pathlib import Path
import socket
import tempfile
import unittest

from fastapi.testclient import TestClient
from openapi_schema_validator import OAS30ReadValidator
from openapi_spec_validator import validate
from PIL import Image
import yaml

from app.auth import hasher, token_hash
from app.database import ROOT, connect
from app.demo import prepare_demo
from app.images import MAX_SIZE
from app.local_db import local_database
from app.main import create_app
from app.viewer import attach_viewer
from tests.test_validation import POST, USER


def photo(fmt="PNG"):
    buf = BytesIO()
    Image.new("RGB", (4, 4), "red").save(buf, fmt)
    return {"image": ("photo." + fmt.lower(), buf.getvalue(), "image/" + fmt.lower())}


class ApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        base = ROOT / ".local"
        base.mkdir(exist_ok=True)
        tmp = Path(cls.enterClassContext(tempfile.TemporaryDirectory(dir=base)))
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
        cls.url = cls.enterClassContext(local_database(tmp, port))
        cls.folder = tmp / "uploads"
        cls.api = cls.enterClassContext(TestClient(create_app(cls.url, cls.folder)))

    def setUp(self):
        with connect(self.url) as db:
            db.execute("TRUNCATE sessions, posts, users, images RESTART IDENTITY")

    def account(self, user=USER, files=None):
        response = self.api.post("/api/registration", data=user, files=files)
        self.assertEqual(response.status_code, 200, response.text)
        item = response.json()["item"]
        self.assertEqual(item, {"id": item["id"], "username": user["username"], "status": "active"})
        login = self.api.post("/api/login", json={k: user[k] for k in ("username", "password")})
        self.assertEqual(login.status_code, 200)
        info = login.json()
        self.assertEqual(info, dict(id=item["id"], username=user["username"],
                                    roles=["R_USER"], token=info["token"]))
        return {"X-Auth-Token": info["token"]}

    def create(self, headers, files=None):
        result = self.api.post("/api/createPost", data=POST, files=files, headers=headers)
        self.assertEqual(result.status_code, 200, result.text)
        item = result.json()["item"]
        self.assertEqual(set(item), set(POST) | {"id", "authorId", "mainImage", "createdAt"})
        self.assertEqual({k: item[k] for k in POST}, POST)
        return item

    def test_database_view(self):
        app = create_app(self.url, self.folder)
        attach_viewer(app)
        headers = self.account()
        with TestClient(app) as view:
            self.assertNotIn(USER["phone"], view.get("/database?table=users").text)
            self.assertNotIn(USER["username"], view.get("/database?table=users").text)
            sessions = view.get("/database?table=sessions").text
            self.assertNotIn(headers["X-Auth-Token"], sessions)
            self.assertNotIn(token_hash(headers["X-Auth-Token"]), sessions)
            self.assertIn("FK → users.id", view.get("/database?view=columns").text)
            self.assertEqual(view.get("/database?table=pg_roles").status_code, 404)
            self.assertEqual(view.post("/database").status_code, 405)
            self.assertIn("Таблица пока пуста", view.get("/database").text)
            self.api.post("/api/createPost", headers=headers, data=POST | {"title": "<b>Тест</b>"})
            self.assertIn("&lt;b&gt;Тест&lt;/b&gt;", view.get("/database").text)

    def test_demo_seed(self):
        prepare_demo(self.url, self.folder)
        prepare_demo(self.url, self.folder)
        feed = self.api.get("/api/posts").json()
        self.assertEqual(len(feed), 3)
        self.assertEqual(len({p["authorId"] for p in feed}), 2)
        self.assertEqual(self.api.get(feed[0]["mainImage"]["cdnUrl"]).status_code, 200)
        app = create_app(self.url, self.folder)
        attach_viewer(app, demo=True)
        with TestClient(app) as view:
            self.assertIn("anna01", view.get("/database?table=users").text)
            for key in ("users", "images", "posts", "sessions", "schema_migrations"):
                for mode in ("rows", "columns"):
                    response = view.get(f"/database?table={key}&view={mode}")
                    self.assertIn(f"public.{key}", response.text)

    def test_contract(self):
        spec = self.api.get("/openapi.json").json()
        validate(spec)
        self.assertEqual(spec, yaml.safe_load(self.api.get("/openapi.yaml").text))
        self.assertIn("SwaggerUIBundle", self.api.get("/").text)
        self.assertEqual(self.api.get("/assets/swagger-ui.css").status_code, 200)
        self.assertEqual(self.api.get("/assets/missing").status_code, 404)
        self.assertEqual(self.api.get("/health").json(), {"status": "ok", "database": "postgresql"})

    def test_response_examples(self):
        spec = self.api.get("/openapi.json").json()
        validator = OAS30ReadValidator(spec, format_checker=OAS30ReadValidator.FORMAT_CHECKER)
        for path, operations in spec["paths"].items():
            for method, operation in operations.items():
                for status, response in operation["responses"].items():
                    if "$ref" in response:
                        response = spec["components"]["responses"][response["$ref"].split("/")[-1]]
                    if status == "204":
                        self.assertNotIn("content", response)
                        continue
                    content = response["content"]["application/json"]
                    examples = ([content["example"]] if "example" in content else
                                [e["value"] for e in content.get("examples", {}).values()])
                    with self.subTest(path=path, method=method, status=status):
                        self.assertTrue(examples)
                        for example in examples:
                            validator.evolve(schema=content["schema"]).validate(example)
                            if int(status) >= 400:
                                self.assertEqual(example["code"], int(status))

    def test_registration_errors(self):
        self.account()
        for data, expected in [
            ({}, {key: "3" for key in USER}),
            (USER | {"firstName": ""}, {"firstName": "1"}),
            (USER | {"phone": "+79990000002"}, {"username": "2"}),
            (USER | {"username": "maria2"}, {"phone": "4"}),
            (USER, {"username": "2", "phone": "4"}),
        ]:
            with self.subTest(expected=expected):
                response = self.api.post("/api/registration", data=data, files=photo())
                self.assertEqual(response.status_code, 400)
                errors = response.json()["message"]
                self.assertEqual({e["path"]: e["code"] for e in errors if e["message"]}, expected)
        with connect(self.url) as db:
            self.assertEqual(db.execute("SELECT count(*) FROM users").fetchone()["count"], 1)
            self.assertEqual(db.execute("SELECT count(*) FROM images").fetchone()["count"], 0)

    def test_hashes_avatar_and_session_expiry(self):
        headers = self.account(files=photo())
        with connect(self.url) as db:
            row = db.execute("SELECT password_hash,avatar_id FROM users").fetchone()
            self.assertTrue(hasher.verify(row["password_hash"], USER["password"]))
            self.assertIsNotNone(row["avatar_id"])
            session = db.execute("SELECT token_hash FROM sessions").fetchone()
            self.assertEqual(session["token_hash"], token_hash(headers["X-Auth-Token"]))
            db.execute("UPDATE sessions SET expires_at=now()")
        self.assertEqual(self.api.post("/api/createPost", headers=headers, data=POST).status_code, 403)

    def test_login_errors(self):
        self.account()
        for body, expected in [({}, 400), ([], 400), ({"username": "abc"}, 400),
                               (USER | {"username": "!"}, 400), (USER | {"password": "bad"}, 401),
                               (USER | {"username": "nobody"}, 401)]:
            response = self.api.post("/api/login", json=body)
            self.assertEqual(response.status_code, expected)
            self.assertEqual(response.json()["code"], expected)
        self.assertEqual(self.api.post("/api/login", content=b"{").status_code, 400)
        self.assertEqual(self.api.post("/api/login", content=b"x" * 17000).status_code, 400)
        with connect(self.url) as db:
            db.execute("UPDATE users SET status='inactive'")
        self.assertEqual(self.api.post("/api/login", json=USER).status_code, 401)

    def test_feed_and_restart(self):
        self.assertEqual(self.api.get("/api/posts").json(), [])
        headers = self.account()
        first = self.create(headers)
        self.assertIsNone(first["mainImage"])
        second = self.create(headers, photo("JPEG"))
        self.assertEqual(second["authorId"], 1)
        with TestClient(create_app(self.url, self.folder)) as restarted:
            self.assertEqual(restarted.get("/api/posts").json(), [second, first])
            self.assertEqual(restarted.get("/api/posts/2", headers=headers).json(), second)
            self.assertEqual(restarted.get(second["mainImage"]["cdnUrl"]).content, photo("JPEG")["image"][1])

    def test_token_and_id(self):
        headers = self.account()
        for auth in ({}, {"X-Auth-Token": "unknown"}):
            for method, path in [("post", "/api/createPost"), ("get", "/api/posts/1"),
                                 ("patch", "/api/posts/1"), ("delete", "/api/posts/1")]:
                self.assertEqual(self.api.request(method, path, headers=auth).status_code, 403)
        self.assertEqual(self.api.get("/api/posts/xyz", headers=headers).status_code, 400)
        self.assertEqual(self.api.get("/api/posts/1", headers=headers).status_code, 404)
        self.assertEqual(self.api.delete("/api/posts/1", headers=headers).status_code, 404)

    def test_post_errors(self):
        headers = self.account()
        self.assertEqual(self.api.post("/api/createPost", headers=headers).status_code, 400)
        for file in [("x.gif", b"x", "image/gif"), ("x.jpg", b"text", "image/jpeg"),
                     ("x.jpg", photo()["image"][1], "image/jpeg"),
                     ("x.png", b"x" * (MAX_SIZE + 1), "image/png")]:
            result = self.api.post("/api/createPost", data=POST, headers=headers, files={"image": file})
            self.assertEqual(result.status_code, 400)
        self.assertEqual(self.api.get("/api/posts").json(), [])
        self.assertEqual(self.api.get("/media/admin.pass").status_code, 404)

    def test_photo_size_boundary(self):
        headers = self.account()
        jpeg = photo("JPEG")["image"][1]
        data = jpeg.ljust(MAX_SIZE, b"\x00")
        for size, expected in [(data, 200), (data + b"x", 400)]:
            files = {"image": ("photo.jpg", size, "image/jpeg")}
            result = self.api.post("/api/createPost", headers=headers, data=POST, files=files)
            self.assertEqual(result.status_code, expected)
        posts = self.api.get("/api/posts").json()
        self.assertEqual(len(posts), 1)
        self.assertEqual(self.api.get(posts[0]["mainImage"]["cdnUrl"]).content, data)

    def test_publication_field_boundaries(self):
        headers = self.account()
        data = dict(title="А" * 40, description="Б" * 100, content="В" * 1000)
        result = self.api.post("/api/createPost", data=data, headers=headers)
        self.assertEqual(result.status_code, 200)
        path = "/api/posts/" + str(result.json()["item"]["id"])
        for field in data:
            for value in ("", data[field] + "я"):
                with self.subTest(field=field, length=len(value)):
                    form = data | {field: value}
                    self.assertEqual(self.api.post("/api/createPost", data=form, headers=headers).status_code, 400)
                    self.assertEqual(self.api.patch(path, data={field: value}, headers=headers).status_code, 400)
        saved = self.api.get(path, headers=headers).json()
        self.assertEqual({key: saved[key] for key in data}, data)
        self.assertIsNone(saved["mainImage"])
        self.assertEqual(self.api.get("/api/posts").json(), [saved])

    def test_owner_only(self):
        owner = self.account()
        other = self.account(USER | {"phone": "+79990000002", "username": "reader"})
        item = self.create(owner, photo())
        path = "/api/posts/1"
        self.assertEqual(self.api.patch(path, headers=other, data={"title": "B"}).status_code, 403)
        self.assertEqual(self.api.delete(path, headers=other).status_code, 403)
        self.assertEqual(self.api.get(path, headers=other).json(), item)
        for data in ({}, {"removeImage": "x"}, {"title": ""}):
            self.assertEqual(self.api.patch(path, headers=owner, data=data).status_code, 400)
        updated = self.api.patch(path, headers=owner, data={"title": "A"}).json()
        self.assertEqual(updated, item | {"title": "A"})
        self.assertEqual(self.api.delete(path, headers=owner).status_code, 204)
        self.assertEqual(self.api.get(path, headers=owner).status_code, 404)
        self.assertEqual(self.api.get(item["mainImage"]["cdnUrl"]).status_code, 404)

    def test_replace_and_remove_image(self):
        headers = self.account()
        original = self.create(headers, photo())["mainImage"]["cdnUrl"]
        path = "/api/posts/1"
        remove = {"removeImage": "true"}
        self.assertEqual(self.api.patch(path, headers=headers, files=photo(), data=remove).status_code, 400)
        new = self.api.patch(path, headers=headers, files=photo("JPEG")).json()["mainImage"]["cdnUrl"]
        self.assertEqual(self.api.get(original).status_code, 404)
        self.assertEqual(self.api.get(new).status_code, 200)
        self.assertIsNone(self.api.patch(path, headers=headers, data=remove).json()["mainImage"])
        self.assertEqual(self.api.get(new).status_code, 404)
