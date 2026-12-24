import re
import string
from datetime import date

from .errors import ApiError, field, invalid

FIELDS = ("firstName", "lastName", "username", "phone", "birthDay", "password")
LOGIN = re.compile(r"[A-Za-z0-9]{3,20}")
LIMITS = {"title": 40, "description": 100, "content": 1000}


def valid_age(value, today):
    if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        return False
    try:
        born = date.fromisoformat(value)
    except ValueError:
        return False
    age = today.year - born.year - ((today.month, today.day) < (born.month, born.day))
    return 18 <= age <= 100


def valid_password(value):
    groups = (string.ascii_lowercase, string.ascii_uppercase, string.digits, string.punctuation)
    return (8 <= len(value) <= 12 and value.isascii() and value.isprintable()
            and " " not in value and all(any(c in g for c in value) for g in groups))


def registration_fields(form):
    data = {}
    errors = []
    for key in FIELDS:
        value = form.get(key)
        if not isinstance(value, str) or not value.strip():
            errors.append(field(key, "Это значение не должно быть пустым", 1))
            continue
        if key in ("firstName", "lastName"):
            value = value.strip()
            if not 3 <= len(value) <= 20 or not value.isprintable():
                errors.append(field(key, "Значение не должно быть менее 3 и более 20 символов"))
        elif key == "username" and not LOGIN.fullmatch(value):
            errors.append(field(key, "Логин должен содержать от 3 до 20 латинских букв или цифр"))
        elif key == "phone" and not re.fullmatch(r"\+[0-9]{11}", value):
            errors.append(field(key, "Укажите верный номер телефона"))
        elif key == "birthDay" and not valid_age(value, date.today()):
            errors.append(field(key, "Укажите верную дату рождения"))
        elif key == "password" and not valid_password(value):
            errors.append(field(key, "Пароль от 8 до 12 символов, нужны латинские буквы разного регистра, цифра и спецсимвол"))
        data[key] = value
    if not data:
        errors = [field(key, "Заполните обязательные поля", 3) for key in FIELDS]
    if errors:
        raise invalid(errors)
    return data


def post_fields(form, partial=False):
    data = {}
    for key, limit in LIMITS.items():
        if partial and key not in form:
            continue
        value = form.get(key)
        if not isinstance(value, str) or not value.strip():
            raise ApiError(400, "Невозможно создать пост, заполните поля" if not partial else f"Заполните поле {key}")
        if len(value) > limit or "\0" in value:
            raise ApiError(400, f"Недопустимое значение {key}. Максимум {limit} символов")
        data[key] = value.strip()
    return data
