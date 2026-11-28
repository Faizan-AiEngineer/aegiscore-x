"""Start or stop a project-local PostgreSQL cluster using verified portable binaries."""
import argparse
import json
import os
import subprocess
from pathlib import Path
from secrets import token_urlsafe

import psycopg
from psycopg.conninfo import make_conninfo

ROOT = Path(".runtime/phase2").resolve()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("start", "stop", "restart"))
    parser.add_argument("--bin", type=Path, default=ROOT / "postgresql/pgsql/bin")
    parser.add_argument("--port", type=int, default=55432)
    parser.add_argument("--mode", choices=("fast", "immediate"), default="fast")
    args = parser.parse_args()
    data = ROOT / "pgdata"
    access = ROOT / "postgres-access.json"
    ROOT.mkdir(parents=True, exist_ok=True)
    os.environ["TEMP"] = os.environ["TMP"] = str(ROOT)
    if args.command == "start" and not access.exists():
        password = token_urlsafe(32)
        dsn = make_conninfo(host="127.0.0.1", port=args.port, user="aegis_research",
                            password=password, dbname="postgres", connect_timeout=4)
        with access.open("x", encoding="utf-8") as target:
            json.dump({"dsn": dsn, "port": args.port}, target)
    configured = json.loads(access.read_text(encoding="utf-8"))
    if configured["port"] != args.port:
        parser.error("The configured cluster has a different port.")
    if args.command == "start" and not (data / "PG_VERSION").is_file():
        password_file = ROOT / "pg-init-password"
        if password_file.exists():
            parser.error("An initial setup is pending. Inspect .runtime/phase2 before retrying.")
        with password_file.open("x", encoding="utf-8") as target:
            target.write(psycopg.conninfo.conninfo_to_dict(configured["dsn"])["password"] + "\n")
        try:
            subprocess.run([args.bin / "initdb.exe", "-D", data, "--no-locale", "--encoding=UTF8",
                            "--auth=scram-sha-256", "--username=aegis_research",
                            f"--pwfile={password_file}"], check=True)
        finally:
            password_file.unlink(missing_ok=True)
    pg_ctl = args.bin / "pg_ctl.exe"
    options = f"-h 127.0.0.1 -p {args.port} -c fsync=on -c synchronous_commit=on"
    command = [pg_ctl, "-D", data, "-w", "-t", "30"]
    if args.command in {"restart", "stop"}:
        command.extend(("-m", args.mode))
    if args.command in {"start", "restart"}:
        command.extend(("-l", ROOT / "postgres.log", "-o", options))
    subprocess.run([*command, args.command], check=True)
    if args.command != "stop":
        with psycopg.connect(configured["dsn"]) as db:
            print(db.execute("SELECT version()").fetchone()[0])
            print("WAL sync:", db.execute("SHOW synchronous_commit").fetchone()[0])
    print(f"PostgreSQL {args.command} completed on the project-local profile.")


if __name__ == "__main__":
    main()

