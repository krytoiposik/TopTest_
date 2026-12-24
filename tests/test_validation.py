from datetime import date
import unittest

from app.errors import ApiError
from app.validation import post_fields, registration_fields, valid_age, valid_password

USER = dict(firstName="Мария", lastName="Иванова", username="maria123",
            phone="+79990000001", birthDay="2000-05-15", password="Demo123!")
POST = dict(title="Путешествие", description="Описание", content="Текст поста")


class ValidationTests(unittest.TestCase):
    def test_age(self):
        today = date(2026, 12, 23)
        for value in ("2008-12-23", "1925-12-24", "1926-12-23", "2000-02-29"):
            self.assertTrue(valid_age(value, today), value)
        for value in ("2008-12-24", "1925-12-23", "2001-02-29", "2000-1-2", ""):
            self.assertFalse(valid_age(value, today), value)

    def test_password(self):
        for value in ("Demo123!", "Abcdefgh123!"):
            self.assertTrue(valid_password(value))
        for value in ("Demo12!", "Abcdefghi123!", "demo123!", "DEMO123!", "Demo1234",
                      "Demo!!!!", "Нello123!", "D mo123!"):
            self.assertFalse(valid_password(value), value)

    def test_name_lengths(self):
        for key in ("firstName", "lastName", "username"):
            for length in (3, 20):
                user = USER | {key: "x" * length}
                self.assertEqual(registration_fields(user), user)
            for length in (2, 21):
                with self.subTest(field=key, length=length), self.assertRaises(ApiError):
                    registration_fields(USER | {key: "x" * length})

    def test_cyrillic_names(self):
        for first, last in (("Алёна", "Ёлкина"), ("Alyona", "Yolkina"), ("  Алёна  ", "Ёлкина")):
            with self.subTest(first=first, last=last):
                form = USER | {"firstName": first, "lastName": last}
                result = registration_fields(form)
                self.assertEqual(result["firstName"], first.strip())
                self.assertEqual(result["lastName"], last.strip())
        for field in ("firstName", "lastName"):
            for name in ("Ёл", "ё" * 21):
                with self.subTest(field=field, name=name), self.assertRaises(ApiError):
                    registration_fields(USER | {field: name})

    def test_invalid_registration(self):
        for key, value in [("username", "Тест"), ("username", "user-123"),
                           ("phone", "79990000001"), ("phone", "+1234567890"),
                           ("phone", "+123456789012"), ("phone", "+1234567890a"),
                           ("birthDay", "2020-12-15"), ("password", "password")]:
            with self.subTest(field=key, value=value), self.assertRaises(ApiError) as error:
                registration_fields(USER | {key: value})
            self.assertEqual(error.exception.body["message"][0]["path"], key)

    def test_post_limits(self):
        for key, limit in [("title", 40), ("description", 100), ("content", 1000)]:
            data = POST | {key: "я" * limit}
            self.assertEqual(post_fields(data), data)
            for value in ("а" * (limit + 1), "  ", None):
                with self.assertRaises(ApiError):
                    post_fields(POST | {key: value})
        self.assertEqual(post_fields({"title": " Новый "}, partial=True), {"title": "Новый"})
