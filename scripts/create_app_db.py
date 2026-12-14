"""Create (or re-key) the `studio` app role and its two databases.

Called by scripts/setup-postgres.ps1 while pg_hba.conf temporarily trusts
localhost. Stdlib only. The generated password goes straight into psql's stdin
and the git-ignored .env file; it is never printed.
"""

from __future__ import annotations

import argparse
import re
import secrets
import subprocess
import sys
from pathlib import Path

ROLE = "studio"
DATABASES = ("studio", "studio_test")


def run_psql(psql: str, sql: str) -> None:
    proc = subprocess.run(
        [psql, "-h", "127.0.0.1", "-U", "postgres", "-d", "postgres", "-v", "ON_ERROR_STOP=1", "-q", "-X"],
        input=sql,
        text=True,
        capture_output=True,
    )
    if proc.returncode != 0:
        # psql errors never echo the password literal from stdin, but redact defensively.
        sys.stderr.write(re.sub(r"PASSWORD '[^']*'", "PASSWORD '***'", proc.stderr))
        raise SystemExit(proc.returncode)


def set_env(env_file: Path, example: Path, values: dict[str, str]) -> None:
    text = env_file.read_text(encoding="utf-8") if env_file.exists() else example.read_text(encoding="utf-8")
    for key, value in values.items():
        line = f"{key}={value}"
        pattern = re.compile(rf"^{re.escape(key)}=.*$", re.MULTILINE)
        text = pattern.sub(lambda _m: line, text) if pattern.search(text) else text.rstrip("\n") + f"\n{line}\n"
    env_file.write_text(text, encoding="utf-8")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--psql", required=True)
    ap.add_argument("--env-file", required=True, type=Path)
    ap.add_argument("--env-example", required=True, type=Path)
    args = ap.parse_args()

    password = secrets.token_urlsafe(32)  # ~256 bits, URL-safe so no escaping in the DSN

    # Role: create or re-key. Least privilege: no superuser, no CREATEROLE, no
    # CREATEDB. It owns its two databases, which is enough for migrations and
    # for creating the (trusted) citext extension.
    create_dbs = "\n".join(
        f"SELECT 'CREATE DATABASE {db} OWNER {ROLE}' "
        f"WHERE NOT EXISTS (SELECT FROM pg_database WHERE datname = '{db}')\\gexec\n"
        f"ALTER DATABASE {db} OWNER TO {ROLE};"
        for db in DATABASES
    )
    sql = f"""
DO $$ BEGIN
  IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = '{ROLE}') THEN
    CREATE ROLE {ROLE} LOGIN NOSUPERUSER NOCREATEROLE NOCREATEDB;
  END IF;
END $$;
ALTER ROLE {ROLE} WITH LOGIN NOSUPERUSER NOCREATEROLE NOCREATEDB PASSWORD '{password}';
{create_dbs}
"""
    run_psql(args.psql, sql)

    base = f"postgresql+asyncpg://{ROLE}:{password}@127.0.0.1:5432"
    set_env(
        args.env_file,
        args.env_example,
        {"DATABASE_URL": f"{base}/studio", "TEST_DATABASE_URL": f"{base}/studio_test"},
    )
    print(f"  role '{ROLE}' ready; databases {', '.join(DATABASES)} owned by it; connection strings saved to {args.env_file}")


if __name__ == "__main__":
    main()
