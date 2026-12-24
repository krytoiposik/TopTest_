\conninfo
\dt public.*
SELECT id, username, status FROM users ORDER BY id;
SELECT p.id, p.title, u.username AS author, p.main_image_id
FROM posts p JOIN users u ON u.id = p.author_id ORDER BY p.id;
SELECT id, mime_type, size_bytes FROM images ORDER BY id;
SELECT id, user_id, expires_at FROM sessions ORDER BY id;
