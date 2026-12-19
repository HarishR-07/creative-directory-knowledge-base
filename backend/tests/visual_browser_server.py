"""Serve a disposable synthetic catalogue for local browser verification only."""
import os
from pathlib import Path
import secrets
import sqlite3
import subprocess
import sys
import tempfile
from contextlib import nullcontext

from visual_benchmark import catalogue
from app.auth import password_hash

with (nullcontext(os.environ["M19_BROWSER_DATABASE_DIR"]) if os.environ.get("M19_BROWSER_DATABASE_DIR")
      else tempfile.TemporaryDirectory(prefix="m19-browser-")) as directory:
    path = Path(directory) / "synthetic.db"
    engine, db = catalogue()
    connection = sqlite3.connect(path)
    db.connection().connection.driver_connection.backup(connection)
    connection.close()
    db.close()
    engine.dispose()
    env = dict(os.environ, DATABASE_URL="sqlite:///" + path.as_posix(), APP_SECRET_KEY=secrets.token_hex(32),
               ADMIN_USERNAME="synthetic-browser", ADMIN_PASSWORD_HASH=password_hash.hash("synthetic-browser-test"))
    subprocess.run([sys.executable, "-B", "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1",
                    "--port", "8101"], env=env, check=True)
