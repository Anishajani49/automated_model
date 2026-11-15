"""Steps 7 and 8: the program's memory.

Step 7 - have we seen it?  Look each filing's ID up in our database.
Step 8 - save it.          Store every new filing straight away, raw, before
                           anything else happens to it.

Each saved filing has a STATUS:
  "new"      - one of our companies, waiting to be downloaded (step 10)
  "done"     - downloaded (or nothing to download); never touched again
  "skipped"  - not one of our companies; stored for the record, not downloaded
  "baseline" - seen on the very first run and recorded without downloading,
               so the first run doesn't flood us with the whole day's filings
               (unless BACKFILL_ON_FIRST_RUN is switched on)

Why save first and mark "done" later? If the program crashes after saving but
before downloading, the filing is still "new" and gets retried on the next
check. Nothing is lost, and nothing is handled twice.

The database is one file (data/seen.db) using SQLite, which is built into Python.
"""

import os
import sqlite3
from datetime import datetime

from app.clock import now_in_india

COLUMNS = ["id", "company", "symbol", "link", "link_type", "subject", "summary",
           "time_text", "published", "time_problem", "raw_xml", "first_seen",
           "status", "local_path"]


class Memory:
    def __init__(self, path):
        folder = os.path.dirname(path)
        if folder:
            os.makedirs(folder, exist_ok=True)
        self.db = sqlite3.connect(path)
        self.db.row_factory = sqlite3.Row
        self.db.execute("""
            CREATE TABLE IF NOT EXISTS filings (
                id           TEXT PRIMARY KEY,
                company      TEXT NOT NULL,
                link         TEXT,
                link_type    TEXT,
                subject      TEXT,
                summary      TEXT,
                time_text    TEXT,
                published    TEXT,
                time_problem TEXT,
                raw_xml      TEXT,
                first_seen   TEXT NOT NULL,
                status       TEXT NOT NULL
            )""")
        # Databases made by the earlier version lack these two columns: add them.
        existing = {row[1] for row in self.db.execute("PRAGMA table_info(filings)")}
        for column in ("symbol", "local_path"):
            if column not in existing:
                self.db.execute(f"ALTER TABLE filings ADD COLUMN {column} TEXT")
        self.db.commit()

    def close(self):
        self.db.close()

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()

    # ---- step 7: have we seen it? ----
    def is_empty(self) -> bool:
        return self.db.execute("SELECT COUNT(*) FROM filings").fetchone()[0] == 0

    def has_seen(self, filing_id: str) -> bool:
        row = self.db.execute("SELECT 1 FROM filings WHERE id = ?", (filing_id,)).fetchone()
        return row is not None

    # ---- step 8: save it ----
    def save_new(self, filings, now: datetime = None, symbol_for=lambda company: None,
                 backfill_first_run=False):
        """Save filings we haven't seen. Returns (newly saved filings, first_run).

        symbol_for(company) gives a symbol for our companies, None for others.
        """
        now = now or now_in_india()
        first_run = self.is_empty()
        saved = []
        for f in filings:
            if self.has_seen(f.id):
                continue
            symbol = symbol_for(f.company)
            if first_run and not (backfill_first_run and symbol):
                status = "baseline"
            elif symbol:
                status = "new"
            else:
                status = "skipped"
            f.symbol, f.status = symbol, status
            self.db.execute(
                f"INSERT INTO filings ({', '.join(COLUMNS)}) VALUES ({', '.join('?' * len(COLUMNS))})",
                (f.id, f.company, symbol, f.link, f.link_type, f.subject, f.summary, f.time_text,
                 f.published.isoformat() if f.published else None, f.time_problem,
                 f.raw_xml, now.isoformat(), status, None))
            saved.append(f)
        self.db.commit()  # all of this check's new filings are written together
        return saved, first_run

    # ---- used by step 10 ----
    def pending(self):
        """Our companies' filings waiting to be downloaded (oldest first)."""
        return self.db.execute(
            "SELECT * FROM filings WHERE status = 'new' ORDER BY published, id").fetchall()

    def mark_done(self, filing_id: str, local_path: str = None):
        self.db.execute("UPDATE filings SET status = 'done', local_path = ? WHERE id = ?",
                        (local_path, filing_id))
        self.db.commit()

    def count_by_status(self):
        return dict(self.db.execute("SELECT status, COUNT(*) FROM filings GROUP BY status").fetchall())
