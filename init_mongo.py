"""Utwórz użytkownika aplikacji przez prywatne gniazdo systemowe, bez portu TCP."""
import subprocess
import sys
import tempfile
from pathlib import Path
from urllib.parse import quote

from pymongo import MongoClient

root = Path(sys.argv[1])
with tempfile.TemporaryDirectory(prefix="loty-", dir="/tmp") as folder:
    socket = str(Path(folder) / "mongo.sock")
    process = subprocess.Popen(["mongod", "--dbpath", str(root / "data"), "--bind_ip", socket,
                                "--unixSocketPrefix", folder, "--logpath", str(root / "init.log")],
                               stdout=subprocess.DEVNULL)
    try:
        with MongoClient("mongodb://" + quote(socket, safe=""), serverSelectionTimeoutMS=10000) as client:
            password = (root / "password").read_text().strip()
            if not client.loty.command("usersInfo", "loty")["users"]:
                client.loty.command("createUser", "loty", pwd=password,
                                    roles=[{"role": "readWrite", "db": "loty"}])
    finally:
        process.terminate()
        process.wait(timeout=30)
(root / "initialized").touch()
