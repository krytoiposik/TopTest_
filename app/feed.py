from .database import connect
from .errors import not_found

SELECT_POST = """
    SELECT p.id, p.title, p.description, p.content, p.author_id AS "authorId",
           p.created_at AS "createdAt", i.id AS image_id, i.file_path
    FROM posts p LEFT JOIN images i ON i.id = p.main_image_id
"""


def serialize(row, media):
    image_id = row.pop("image_id")
    path = row.pop("file_path")
    row["mainImage"] = {"id": image_id, "cdnUrl": media + path} if image_id else None
    return row


def feed(url, media):
    with connect(url) as db:
        return [serialize(row, media) for row in db.execute(
            SELECT_POST + " ORDER BY p.created_at DESC, p.id DESC"
        )]


def get_post(db, post_id, media):
    row = db.execute(SELECT_POST + " WHERE p.id=%s", (post_id,)).fetchone()
    if not row:
        raise not_found()
    return serialize(row, media)
