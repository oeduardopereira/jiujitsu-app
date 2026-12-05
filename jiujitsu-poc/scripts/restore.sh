#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
file=${1:?Informe caminho de um backup SQLite}
python3 - "$file" <<'PY'
import sqlite3,sys,pathlib
p=pathlib.Path(sys.argv[1]); assert p.is_file()
with sqlite3.connect(p.resolve().as_uri()+'?mode=ro',uri=True) as c:
    assert c.execute('PRAGMA integrity_check').fetchone()[0]=='ok'
    assert c.execute("SELECT 1 FROM sqlite_master WHERE name='users'").fetchone()
PY
read -rp 'Substituir o banco remoto? Digite RESTAURAR: ' answer
[[ "$answer" == RESTAURAR ]] || exit 1
compose=(docker compose --env-file .env.remote -f compose.remote.yaml)
"${compose[@]}" stop app
"${compose[@]}" run --rm -T --no-deps app python -c 'import sys,os; from backend.db import DB; p=DB.with_suffix(".restore"); p.write_bytes(sys.stdin.buffer.read()); os.replace(p,DB); [x.unlink(missing_ok=True) for x in (DB.with_name(DB.name+"-wal"),DB.with_name(DB.name+"-shm"))]' < "$file"
"${compose[@]}" up -d
