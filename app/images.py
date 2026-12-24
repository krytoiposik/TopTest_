from contextlib import contextmanager
from io import BytesIO
from pathlib import Path
from uuid import uuid4

from PIL import Image, UnidentifiedImageError
from starlette.datastructures import UploadFile

from .errors import ApiError, field, invalid

MAX_SIZE = 2 * 1024 * 1024
FORMATS = {".png": ("PNG", "image/png"), ".jpeg": ("JPEG", "image/jpeg"),
           ".jpg": ("JPEG", "image/jpeg")}


def read_image(upload, avatar=False):
    def error(text):
        return invalid([field("image", text)]) if avatar else ApiError(400, text)

    if upload is None or upload == "":
        return None
    if not isinstance(upload, UploadFile):
        raise error("Ожидается файл")
    ext = Path(upload.filename or "").suffix.lower()
    if ext not in FORMATS or upload.content_type != FORMATS[ext][1]:
        raise error("Только JPG, JPEG или PNG")
    data = upload.file.read(MAX_SIZE + 1)
    if len(data) > MAX_SIZE:
        raise error("Максимальный размер 2 МБ")
    try:
        with Image.open(BytesIO(data), formats=["PNG", "JPEG"]) as pic:
            if pic.format != FORMATS[ext][0] or pic.width * pic.height > 24000000:
                raise ValueError()
            pic.verify()
        with Image.open(BytesIO(data)) as pic:
            pic.load()
    except (OSError, ValueError, SyntaxError, UnidentifiedImageError, Image.DecompressionBombError):
        raise error("Некорректное изображение") from None
    return uuid4().hex + ext, upload.content_type, data


@contextmanager
def stored(folder, image):
    if not image:
        yield
        return
    path = folder / image[0]
    try:
        path.write_bytes(image[2])
        yield
    except Exception:
        path.unlink(missing_ok=True)
        raise


def insert_image(db, image):
    if image:
        return db.execute("""
            INSERT INTO images(file_path, mime_type, size_bytes)
            VALUES (%s, %s, %s) RETURNING id
        """, (image[0], image[1], len(image[2]))).fetchone()["id"]


def release_image(db, image_id):
    if image_id is None:
        return None
    row = db.execute("""
        DELETE FROM images i WHERE i.id=%s
        AND NOT EXISTS (SELECT 1 FROM posts WHERE main_image_id=i.id)
        AND NOT EXISTS (SELECT 1 FROM users WHERE avatar_id=i.id)
        RETURNING file_path
    """, (image_id,)).fetchone()
    return row["file_path"] if row else None
