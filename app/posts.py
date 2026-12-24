import logging

from .database import connect
from .errors import ApiError, not_found
from .feed import get_post
from .images import insert_image, read_image, release_image, stored
from .validation import post_fields


def create(url, media, folder, author, form):
    data = post_fields(form)
    image = read_image(form.get("image"))
    with stored(folder, image), connect(url) as db:
        image_id = insert_image(db, image)
        post_id = db.execute("""
            INSERT INTO posts(author_id,title,description,content,main_image_id)
            VALUES (%s,%s,%s,%s,%s) RETURNING id
        """, (author, data["title"], data["description"], data["content"], image_id)).fetchone()["id"]
        return {"item": get_post(db, post_id, media)}


def lock_own_post(db, post_id, author):
    row = db.execute("SELECT author_id,main_image_id FROM posts WHERE id=%s FOR UPDATE",
                     (post_id,)).fetchone()
    if not row:
        raise not_found()
    if row["author_id"] != author:
        raise ApiError(403, "Изменять и удалять пост может только автор", "Forbidden")
    return row["main_image_id"]


def cleanup(folder, filename):
    if filename:
        try:
            (folder / filename).unlink(missing_ok=True)
        except OSError:
            logging.getLogger(__name__).exception("Не удалось удалить старое фото")


def update(url, media, folder, author, post_id, form):
    fields = post_fields(form, partial=True)
    image = read_image(form.get("image"))
    flag = form.get("removeImage", "false")
    if flag not in ("true", "false"):
        raise ApiError(400, "removeImage должен быть true или false")
    remove = flag == "true"
    if image and remove:
        raise ApiError(400, "Нельзя одновременно заменить и удалить фото")
    if not (fields or image or remove):
        raise ApiError(400, "Укажите хотя бы одно изменение")
    old_file = None
    with stored(folder, image), connect(url) as db:
        old_id = lock_own_post(db, post_id, author)
        image_id = insert_image(db, image) if image or remove else old_id
        db.execute("""
            UPDATE posts SET title=COALESCE(%s,title), description=COALESCE(%s,description),
                content=COALESCE(%s,content), main_image_id=%s WHERE id=%s
        """, (fields.get("title"), fields.get("description"), fields.get("content"), image_id, post_id))
        if old_id != image_id:
            old_file = release_image(db, old_id)
        result = get_post(db, post_id, media)
    cleanup(folder, old_file)
    return result


def delete(url, folder, author, post_id):
    with connect(url) as db:
        old_id = lock_own_post(db, post_id, author)
        db.execute("DELETE FROM posts WHERE id=%s", (post_id,))
        old_file = release_image(db, old_id)
    cleanup(folder, old_file)
