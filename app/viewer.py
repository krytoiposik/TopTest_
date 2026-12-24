from fastapi import HTTPException
from fastapi.responses import HTMLResponse
from jinja2 import Environment, FileSystemLoader, select_autoescape
from psycopg import sql

from .database import ROOT, connect

TABLES = {
    "posts": ("Публикации", "id title author_id main_image_id created_at"),
    "users": ("Пользователи", "id status role avatar_id"),
    "images": ("Изображения", "id mime_type size_bytes"),
    "sessions": ("Сеансы", "id user_id expires_at"),
    "schema_migrations": ("Миграции", "filename applied_at"),
}
TEMPLATE = Environment(loader=FileSystemLoader(ROOT / "app"),
                       autoescape=select_autoescape()).get_template("database.html")


def attach_viewer(app, demo=False):
    @app.get("/database", response_class=HTMLResponse)
    def database(table: str = "posts", view: str = "rows"):
        if table not in TABLES or view not in ("rows", "columns"):
            raise HTTPException(404)
        with connect(app.state.url) as db:
            db.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY")
            db.execute("SET LOCAL TIME ZONE 'GMT'")
            info = db.execute("""
                SELECT current_database() AS name, current_setting('server_version') AS version,
                       inet_server_port() AS port, to_char(now(), 'HH24:MI:SS') AS time
            """).fetchone()
            counts = {key: db.execute(sql.SQL("SELECT count(*) AS n FROM public.{}")
                                      .format(sql.Identifier(key))).fetchone()["n"] for key in TABLES}
            columns = db.execute("""
                SELECT a.attname AS name, format_type(a.atttypid, a.atttypmod) AS type,
                       a.attnotnull AS required,
                       (SELECT string_agg(CASE c.contype
                            WHEN 'p' THEN 'PK' WHEN 'u' THEN 'UNIQUE'
                            WHEN 'f' THEN 'FK → ' || c.confrelid::regclass::text || '.id'
                            WHEN 'c' THEN 'CHECK' END, ', ' ORDER BY c.contype)
                        FROM pg_constraint c
                        WHERE c.conrelid = a.attrelid AND a.attnum = ANY(c.conkey)) AS rules
                FROM pg_attribute a
                WHERE a.attrelid = to_regclass(%s) AND a.attnum > 0 AND NOT a.attisdropped
                ORDER BY a.attnum
            """, ("public." + table,)).fetchall()
            fields = TABLES[table][1].split()
            if demo and table == "users":
                fields.insert(1, "username")
            order = "applied_at" if table == "schema_migrations" else "id"
            rows = db.execute(sql.SQL("SELECT {} FROM public.{} ORDER BY {} DESC LIMIT 50").format(
                sql.SQL(", ").join(map(sql.Identifier, fields)), sql.Identifier(table), sql.Identifier(order)
            )).fetchall() if view == "rows" else []
        body = TEMPLATE.render(info=info, tables=TABLES, table=table, view=view, counts=counts,
                               fields=fields, columns=columns, rows=rows, demo=demo)
        return HTMLResponse(body, headers={
            "Cache-Control": "no-store",
            "Content-Security-Policy": "default-src 'none'; style-src 'unsafe-inline'; frame-ancestors 'none'",
            "Referrer-Policy": "no-referrer",
        })
