import json
import sqlite3
from contextlib import closing
from pathlib import Path
import threading
import time

ROOT = Path(__file__).resolve().parents[2]
DB_PATH = ROOT / "data" / "uploads" / "db.sqlite3"
_lock = threading.Lock()

def init_db():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    with _lock, closing(sqlite3.connect(str(DB_PATH))) as conn:
        cur = conn.cursor()
        cur.execute('''
            CREATE TABLE IF NOT EXISTS uploads (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                filename TEXT,
                filepath TEXT,
                uploaded_at TEXT,
                uploader TEXT,
                filetype TEXT,
                rows INTEGER,
                columns INTEGER,
                encrypted INTEGER DEFAULT 0
            )
        ''')
        # Ensure encrypted column exists for older DBs
        cur.execute("PRAGMA table_info(uploads)")
        cols = [r[1] for r in cur.fetchall()]
        if 'encrypted' not in cols:
            try:
                cur.execute("ALTER TABLE uploads ADD COLUMN encrypted INTEGER DEFAULT 0")
            except Exception:
                pass
        conn.commit()

def storage_path(filepath):
    """Keep in-project references portable across moves of the project root."""
    path = Path(filepath)
    return path.relative_to(ROOT).as_posix() if path.is_relative_to(ROOT) else str(path)


def record_upload(filename, filepath, uploader="anonymous", filetype="csv", rows=None, columns=None, encrypted: int = 0):
    """Record an upload into the uploads DB.

    encrypted: 0 or 1 flag indicating whether the stored file is encrypted
    """
    init_db()
    filepath = storage_path(filepath)
    uploaded_at = time.strftime("%Y-%m-%d %H:%M:%S")
    with _lock, closing(sqlite3.connect(str(DB_PATH))) as conn:
        cur = conn.cursor()
        cur.execute(
            "INSERT INTO uploads (filename, filepath, uploaded_at, uploader, filetype, rows, columns, encrypted) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (filename, str(filepath), uploaded_at, uploader, filetype, rows, columns, int(bool(encrypted)))
        )
        conn.commit()
        return cur.lastrowid

def list_uploads(limit=50):
    init_db()
    with _lock, closing(sqlite3.connect(str(DB_PATH))) as conn:
        cur = conn.cursor()
        cur.execute("SELECT id, filename, filepath, uploaded_at, uploader, filetype, rows, columns, encrypted FROM uploads ORDER BY id DESC LIMIT ?", (limit,))
        rows = cur.fetchall()
        return [dict(id=r[0], filename=r[1], filepath=str(ROOT / r[2]) if r[2] else r[2], uploaded_at=r[3], uploader=r[4], filetype=r[5], rows=r[6], columns=r[7], encrypted=bool(r[8])) for r in rows]


def latest_csv_pair():
    """Find a company and invoice CSV from the same upload for the standalone trainer."""
    # A completed upload can share one or both files with datasets/.
    history = ROOT / "data" / "accumulated" / "upload_history.json"
    if history.is_file():
        for entry in reversed(json.loads(history.read_text(encoding="utf-8"))):
            names = entry.get("companies_file"), entry.get("invoices_file")
            if all(names):
                pair = tuple(ROOT / name for name in names)
                if all(p.suffix.lower() == ".csv" and p.is_file() for p in pair):
                    return pair

    # Older installations used job directories or dated folders.
    uploads = DB_PATH.parent
    if uploads.is_dir():
        folders = (p for p in uploads.iterdir() if p.is_dir())
        for folder in sorted(folders, key=lambda p: p.stat().st_mtime_ns, reverse=True):
            for names in [("companies_file.csv", "invoices_file.csv"), ("companies.csv", "invoices.csv")]:
                pair = tuple(folder / name for name in names)
                if all(p.is_file() for p in pair):
                    return pair

    # Only select historical batches for which both files were registered.
    samples = ROOT / "datasets"
    seen = set()
    for item in list_uploads(limit=-1):
        if not item["filepath"] or item["encrypted"]:
            continue
        path = Path(item["filepath"])
        if path.parent != samples or not path.is_file():
            continue
        seen.add(path.name)
        if path.name in ("companies.csv", "invoices.csv"):
            names = ("companies.csv", "invoices.csv")
        else:
            prefix = path.name.removesuffix("_companies_complete.csv").removesuffix("_invoices.csv")
            names = (prefix + "_companies_complete.csv", prefix + "_invoices.csv")
        if all(name in seen for name in names):
            return tuple(samples / name for name in names)
    raise FileNotFoundError("No complete uploaded company and invoice CSV pair was found")
