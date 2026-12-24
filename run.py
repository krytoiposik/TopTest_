import argparse
import os
from contextlib import nullcontext
from pathlib import Path

import uvicorn
from dotenv import load_dotenv

from app.database import ROOT
from app.local_db import local_database
from app.main import create_app
from app.viewer import attach_viewer


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--demo", action="store_true", help="Run an isolated database with sample posts")
    demo = parser.parse_args().demo
    load_dotenv(ROOT / ".env")
    if demo:
        folder = ROOT / ".local" / "showcase"
        url, port, db_port = None, 8010, 55433
    else:
        folder = ROOT / Path(os.getenv("DATA_DIR", ".local"))
        url = os.getenv("DATABASE_URL")
        port = int(os.getenv("PORT", "8000"))
        db_port = int(os.getenv("PG_LOCAL_PORT", "55432"))
    postgres = nullcontext(url) if url else local_database(folder, db_port)
    with postgres as dsn:
        if demo:
            from app.demo import prepare_demo
            prepare_demo(dsn, folder / "uploads")
        app = create_app(dsn, folder / "uploads")
        if not url:
            attach_viewer(app, demo)
            print(f"PostgreSQL: http://localhost:{port}/database", flush=True)
        print(f"Swagger UI: http://localhost:{port}/docs", flush=True)
        uvicorn.run(app, host="127.0.0.1", port=port, proxy_headers=False)


if __name__ == "__main__":
    main()
