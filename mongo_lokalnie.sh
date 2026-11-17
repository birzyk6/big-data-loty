#!/usr/bin/env bash
# Lokalny serwer testowy z własnym CA i obowiązkowym TLS oraz hasłem.
set -euo pipefail
umask 077
ROOT="${FLIGHTS_STATE:-$PWD/.state}/mongo"
mkdir -p "$ROOT/data"
ROOT=$(cd "$ROOT" && pwd)
if [[ "${1:-start}" == stop ]]; then
  if [[ -f "$ROOT/mongod.pid" ]]; then
    pid=$(cat "$ROOT/mongod.pid")
    if ps -p "$pid" -o command= | grep -Fq -- "$ROOT/data"; then kill -TERM "$pid"; fi
  fi
  exit
fi
if [[ ! -f "$ROOT/server.pem" ]]; then
  openssl req -x509 -newkey rsa:2048 -nodes -days 365 -subj '/CN=Loty local CA' \
    -keyout "$ROOT/ca.key" -out "$ROOT/ca.pem" 2>"$ROOT/openssl.log"
  openssl req -newkey rsa:2048 -nodes -subj '/CN=localhost' \
    -keyout "$ROOT/server.key" -out "$ROOT/server.csr" 2>>"$ROOT/openssl.log"
  echo 'subjectAltName=DNS:localhost,IP:127.0.0.1' > "$ROOT/extensions"
  openssl x509 -req -in "$ROOT/server.csr" -CA "$ROOT/ca.pem" -CAkey "$ROOT/ca.key" \
    -CAcreateserial -days 365 -extfile "$ROOT/extensions" -out "$ROOT/server.crt"
  cat "$ROOT/server.crt" "$ROOT/server.key" > "$ROOT/server.pem.tmp"
  mv "$ROOT/server.pem.tmp" "$ROOT/server.pem"
fi
if [[ ! -s "$ROOT/password" ]]; then openssl rand -hex 24 > "$ROOT/password"; fi
if [[ ! -f "$ROOT/initialized" ]]; then python3 init_mongo.py "$ROOT"; fi
if [[ ! -f "$ROOT/mongod.pid" ]] || ! ps -p "$(cat "$ROOT/mongod.pid")" -o command= | grep -Fq -- "$ROOT/data"; then
  nohup mongod --dbpath "$ROOT/data" --bind_ip 127.0.0.1 --port 27117 --auth \
    --tlsMode requireTLS --tlsCertificateKeyFile "$ROOT/server.pem" --tlsCAFile "$ROOT/ca.pem" \
    --tlsAllowConnectionsWithoutCertificates --logpath "$ROOT/mongod.log" --pidfilepath "$ROOT/mongod.pid" >"$ROOT/start.log" 2>&1 &
fi
python3 - "$ROOT" <<'PY'
from pathlib import Path
import sys
from pymongo import MongoClient
root = Path(sys.argv[1])
with MongoClient("localhost", 27117, tls=True, tlsCAFile=str(root / "ca.pem"),
                 username="loty", password=(root / "password").read_text().strip(),
                 authSource="loty", serverSelectionTimeoutMS=10000) as client:
    client.loty.list_collection_names()
print("Lokalna baza jest gotowa.")
PY
