import os
import secrets
import subprocess
import time
from contextlib import contextmanager
from importlib.util import find_spec
from pathlib import Path

import psycopg
from psycopg import sql


def password(path):
    if not path.exists():
        with open(path, "x", encoding="ascii",
                  opener=lambda p, flags: os.open(p, flags, 0o600)) as f:
            f.write(secrets.token_hex(24))
    return path.read_text(encoding="ascii").strip()


@contextmanager
def local_database(folder, port):
    folder = folder.resolve()
    folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    data = folder / "pgdata"
    data.mkdir(mode=0o700, exist_ok=True)
    binaries = Path(os.environ["PG_BIN"]) if os.getenv("PG_BIN") else (
        Path(find_spec("pgserver").origin).parent / "pginstall" / "bin"
    )

    def run(name, *args):
        program = binaries / (name + (".exe" if os.name == "nt" else ""))
        subprocess.run([program, "-D", data, *args], check=True)

    admin = password(folder / "admin.pass")
    secret = password(folder / "app.pass")
    if not (data / "PG_VERSION").exists():
        run("initdb", "-U", "postgres", "--auth=scram-sha-256",
            "--pwfile=" + str(folder / "admin.pass"), "--encoding=UTF8", "--locale=C")
    server = binaries / ("postgres.exe" if os.name == "nt" else "postgres")
    args = [server, "-D", data, "-h", "127.0.0.1", "-p", str(port)]
    if os.name != "nt":
        args.extend(["-c", "unix_socket_directories="])
    if (data / "postmaster.pid").exists() and subprocess.run(
        [binaries / ("pg_ctl.exe" if os.name == "nt" else "pg_ctl"), "-D", data, "status"],
        stdout=subprocess.DEVNULL
    ).returncode == 0:
        raise RuntimeError("PostgreSQL is already running in this directory")
    with (folder / "postgres.log").open("ab") as log:
        proc = subprocess.Popen(args, stdout=log, stderr=log,
                                creationflags=subprocess.CREATE_NEW_PROCESS_GROUP if os.name == "nt" else 0)
    try:
        for _ in range(300):
            if proc.poll() is not None:
                raise RuntimeError(f"PostgreSQL stopped. See {folder / 'postgres.log'}")
            try:
                pid = (data / "postmaster.pid").read_text(encoding="utf-8").splitlines()
                if len(pid) >= 8 and int(pid[0]) == proc.pid and pid[7].strip() == "ready":
                    break
            except (OSError, ValueError):
                pass
            time.sleep(0.1)
        else:
            raise RuntimeError("PostgreSQL startup timeout")
        with psycopg.connect(host="127.0.0.1", port=port, dbname="postgres",
                             user="postgres", password=admin, autocommit=True) as db:
            if not db.execute("SELECT 1 FROM pg_roles WHERE rolname='toptest'").fetchone():
                db.execute(sql.SQL("CREATE ROLE toptest LOGIN PASSWORD {}").format(sql.Literal(secret)))
            if not db.execute("SELECT 1 FROM pg_database WHERE datname='toptest'").fetchone():
                db.execute("CREATE DATABASE toptest OWNER toptest")
        yield f"postgresql://toptest:{secret}@127.0.0.1:{port}/toptest"
    finally:
        if proc.poll() is None:
            run("pg_ctl", "-m", "fast", "-w", "stop")
        proc.wait(timeout=15)
