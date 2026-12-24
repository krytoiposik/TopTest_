import argparse
import os
import signal
from contextlib import nullcontext
from pathlib import Path

import uvicorn
from dotenv import load_dotenv

from app.database import ROOT
from app.local_db import local_database
from app.main import create_app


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
        app = create_app(dsn, folder / "uploads", port=port)
        print(f"TopTest: http://localhost:{port}/ui/", flush=True)
        print(f"Swagger UI: http://localhost:{port}/docs", flush=True)
        previous = signal.signal(signal.SIGTERM, signal.default_int_handler)
        try:
            uvicorn.run(app, host="127.0.0.1", port=port, proxy_headers=False)
        finally:
            signal.signal(signal.SIGTERM, previous)


if __name__ == "__main__":
    main()
