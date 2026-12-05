#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
umask 077
mkdir -p backups
file="backups/tatame-$(date -u +%Y%m%dT%H%M%SZ).sqlite3"
tmp=$(mktemp backups/.backup.XXXXXX)
trap 'rm -f "$tmp"' EXIT
docker compose --env-file .env.remote -f compose.remote.yaml exec -T app python -c 'import sqlite3,tempfile,sys,os; from backend.db import connect; f=tempfile.NamedTemporaryFile(delete=False); f.close(); c=connect(); d=sqlite3.connect(f.name); c.backup(d); d.close(); c.close(); sys.stdout.buffer.write(open(f.name,"rb").read()); os.unlink(f.name)' > "$tmp"
python3 - "$tmp" <<'PY'
import sqlite3,sys
with sqlite3.connect(sys.argv[1]) as c:
    assert c.execute('PRAGMA integrity_check').fetchone()[0]=='ok'
PY
mv "$tmp" "$file"
echo "$file"
