import os
from contextlib import nullcontext
from pathlib import Path

import uvicorn
from dotenv import load_dotenv

from app.database import ROOT
from app.local_db import local_database
from app.main import create_app


def main():
    load_dotenv(ROOT / ".env")
    folder = ROOT / Path(os.getenv("DATA_DIR", ".local"))
    url = os.getenv("DATABASE_URL")
    port = int(os.getenv("PORT", "8000"))
    postgres = nullcontext(url) if url else local_database(folder, int(os.getenv("PG_LOCAL_PORT", "55432")))
    with postgres as dsn:
        app = create_app(dsn, folder / "uploads")
        print(f"Swagger UI: http://localhost:{port}/docs", flush=True)
        uvicorn.run(app, host="127.0.0.1", port=port, proxy_headers=False)


if __name__ == "__main__":
    main()
