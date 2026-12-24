from starlette.datastructures import Headers, UploadFile

from . import auth, posts, registration
from .database import ROOT, connect, migrate


def prepare_demo(url, folder):
    folder.mkdir(parents=True, exist_ok=True)
    migrate(url)
    with connect(url) as db:
        if db.execute("SELECT id FROM users LIMIT 1").fetchone():
            return

    authors = []
    for i, (name, first, last) in enumerate([
        ("anna01", "Анна", "Орлова"), ("max02", "Максим", "Петров")
    ], 1):
        form = dict(firstName=first, lastName=last, username=name, password="Demo123!",
                    phone=f"+7000000000{i}", birthDay="2000-05-15")
        authors.append(registration.register(url, folder, form)["item"]["id"])
        auth.login(url, form)
    media = "http://localhost:8010/media/"
    posts.create(url, media, folder, authors[0], dict(
        title="Первая запись", description="Знакомство", content="Привет! Это моя первая публикация."))
    posts.create(url, media, folder, authors[1], dict(
        title="Планы на выходные", description="Прогулка", content="В субботу идём на набережную."))
    with (ROOT / "docs" / "TopTest.png").open("rb") as file:
        image = UploadFile(file, filename="TopTest.png", headers=Headers({"content-type": "image/png"}))
        posts.create(url, media, folder, authors[0], dict(
            title="Как устроена база TopTest", description="Схема PostgreSQL",
            content="На схеме показаны таблицы пользователей, постов, изображений и сеансов.", image=image))
