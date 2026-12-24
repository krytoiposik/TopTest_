from psycopg.errors import UniqueViolation

from .auth import hasher
from .database import connect
from .errors import field, invalid
from .images import insert_image, read_image, stored
from .validation import registration_fields


def check_duplicates(db, username, phone):
    rows = db.execute("SELECT username,phone FROM users WHERE username=%s OR phone=%s",
                      (username, phone)).fetchall()
    errors = []
    if any(row["username"] == username for row in rows):
        errors.append(field("username", f'предоставленное имя пользователя "{username}" не является уникальным', 2))
    if any(row["phone"] == phone for row in rows):
        errors.append(field("phone", f'предоставленный телефон "{phone}" не является уникальным', 4))
    if errors:
        raise invalid(errors)


def register(url, folder, form):
    data = registration_fields(form)
    image = read_image(form.get("image"), avatar=True)
    name, phone = data["username"], data["phone"]
    digest = hasher.hash(data["password"])
    try:
        with stored(folder, image), connect(url) as db:
            check_duplicates(db, name, phone)
            avatar_id = insert_image(db, image)
            user = db.execute("""
                INSERT INTO users(username, phone, first_name, last_name, birth_date, password_hash, avatar_id)
                VALUES (%s,%s,%s,%s,%s,%s,%s) RETURNING id,username,status
            """, (name, phone, data["firstName"], data["lastName"], data["birthDay"], digest, avatar_id)).fetchone()
        return {"item": user}
    except UniqueViolation:
        with connect(url) as db:
            check_duplicates(db, name, phone)
        raise
