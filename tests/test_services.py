import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

from app import auth, feed, posts, registration
from app.errors import ApiError
from tests.test_validation import POST, USER


def connection(case, module):
    factory = case.enterContext(patch.object(module, "connect"))
    return factory.return_value.__enter__.return_value


class Accounts(unittest.TestCase):
    def test_missing_and_invalid_login(self):
        for data in ({}, USER | {"username": "a!"}):
            with self.assertRaises(ApiError) as err:
                auth.login("db", data)
            self.assertEqual(err.exception.status, 400)

    def test_login_and_session(self):
        db = connection(self, auth)
        row = dict(id=3, role="R_USER", password_hash=auth.hasher.hash(USER["password"]))
        db.execute.return_value.fetchone.return_value = row
        result = auth.login("db", USER)
        self.assertEqual(result["roles"], ["R_USER"])
        token = result["token"]
        self.assertTrue(token)
        self.assertEqual(db.execute.call_args.args[1], (3, auth.token_hash(token)))
        self.assertEqual(auth.authenticate("db", token), 3)
        db.execute.return_value.fetchone.return_value = None
        for bad in (None, token, "x" * 257):
            with self.assertRaises(ApiError) as err:
                auth.authenticate("db", bad)
            self.assertEqual(err.exception.status, 403)

    def test_bad_password(self):
        db = connection(self, auth)
        db.execute.return_value.fetchone.return_value = {"password_hash": auth.hasher.hash("another")}
        with self.assertRaises(ApiError) as err:
            auth.login("db", USER)
        self.assertEqual(err.exception.status, 401)
        self.assertEqual(db.execute.call_count, 1)

    def test_duplicates(self):
        for key, code in (("username", "2"), ("phone", "4")):
            db = MagicMock()
            db.execute.return_value.fetchall.return_value = [USER]
            with self.assertRaises(ApiError) as err:
                registration.check_duplicates(db, USER["username"] if key == "username" else "other",
                                               USER["phone"] if key == "phone" else "+70000000000")
            self.assertEqual([(e["path"], e["code"]) for e in err.exception.body["message"]], [(key, code)])

    def test_registration(self):
        db = connection(self, registration)
        db.execute.return_value.fetchall.return_value = []
        row = dict(id=1, username=USER["username"], status="active")
        db.execute.return_value.fetchone.return_value = row
        result = registration.register("db", None, USER)
        self.assertEqual(result, {"item": row})
        self.assertTrue(auth.hasher.verify(db.execute.call_args.args[1][5], USER["password"]))


class Publications(unittest.TestCase):
    def setUp(self):
        self.db = connection(self, posts)
        self.row = self.db.execute.return_value.fetchone
        self.folder = Path(self.enterContext(tempfile.TemporaryDirectory()))

    def test_create(self):
        self.row.side_effect = [{"id": 8}, dict(POST, id=8, image_id=None, file_path=None)]
        result = posts.create("db", "/media/", self.folder, 4, POST)
        self.assertEqual(result["item"], dict(POST, id=8, mainImage=None))

    def test_list_and_missing_post(self):
        db = connection(self, feed)
        db.execute.return_value.__iter__.return_value = [dict(id=8, image_id=6, file_path="a.png")]
        self.assertEqual(feed.feed("db", "/media/")[0]["mainImage"], {"id": 6, "cdnUrl": "/media/a.png"})
        self.row.return_value = None
        with self.assertRaises(ApiError) as err:
            feed.get_post(self.db, 9, "/media/")
        self.assertEqual(err.exception.status, 404)

    def test_update(self):
        self.row.side_effect = [dict(author_id=1, main_image_id=None),
                                dict(id=1, title="Новое", image_id=None, file_path=None)]
        result = posts.update("db", "", self.folder, 1, 1, {"title": "Новое"})
        self.assertEqual(result["title"], "Новое")
        self.assertIsNone(result["mainImage"])

    def test_invalid_changes(self):
        for data in ({}, {"removeImage": "other"}, {"content": " "}):
            with self.assertRaises(ApiError) as err:
                posts.update("db", "", self.folder, 1, 1, data)
            self.assertEqual(err.exception.status, 400)
        self.db.execute.assert_not_called()

    def test_owner_only(self):
        for row, status in ((None, 404), (dict(author_id=2), 403)):
            self.row.return_value = row
            with self.assertRaises(ApiError) as err:
                posts.delete("db", self.folder, 1, 1)
            self.assertEqual(err.exception.status, status)

    def test_remove_photo(self):
        path = self.folder / "photo.jpg"
        path.write_bytes(b"test")
        self.row.side_effect = [dict(author_id=1, main_image_id=5), dict(file_path=path.name),
                                dict(id=1, image_id=None, file_path=None)]
        post = posts.update("db", "", self.folder, 1, 1, {"removeImage": "true"})
        self.assertIsNone(post["mainImage"])
        self.assertFalse(path.exists())

    def test_delete(self):
        self.row.return_value = dict(author_id=1, main_image_id=None)
        posts.delete("db", self.folder, 1, 8)
        self.assertIn("DELETE FROM posts", self.db.execute.call_args.args[0])
        self.assertEqual(self.db.execute.call_args.args[1], (8,))
