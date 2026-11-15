"""Steps 7 and 8: the program's memory.

Step 7 - have we seen it?  Look each filing's ID up in our database.
Step 8 - save it.          Store every new filing straight away, raw, before
                           anything else happens to it.

Each saved filing has a STATUS:
  "new"      - saved, not yet handled by steps 9-10 (matching and alerting)
  "done"     - handled; never touched again
  "baseline" - seen on the very first run; recorded but never alerted, so the
               first run doesn't flood clients with the whole day's filings

Why save first and mark "done" later? If the program crashes after saving but
before alerting, the filing is still "new" and gets handled on the next check.
Nothing is lost, and nothing is alerted twice.

The database is one file (data/seen.db) using SQLite, which is built into Python.
"""

import os
import sqlite3
from datetime import datetime

from app.clock import now_in_india

COLUMNS = ["id", "company", "link", "link_type", "subject", "summary",
           "time_text", "published", "time_problem", "raw_xml", "first_seen", "status"]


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
    def save_new(self, filings, now: datetime = None):
        """Save filings we haven't seen. Returns only the newly saved ones.
        On the very first run everything is saved as 'baseline' instead of 'new'."""
        now = now or now_in_india()
        status = "baseline" if self.is_empty() else "new"
        saved = []
        for f in filings:
            if self.has_seen(f.id):
                continue
            self.db.execute(
                f"INSERT INTO filings ({', '.join(COLUMNS)}) VALUES ({', '.join('?' * len(COLUMNS))})",
                (f.id, f.company, f.link, f.link_type, f.subject, f.summary, f.time_text,
                 f.published.isoformat() if f.published else None, f.time_problem,
                 f.raw_xml, now.isoformat(), status))
            saved.append(f)
        self.db.commit()  # all of this check's new filings are written together
        return saved, status

    # ---- used by steps 9-10 ----
    def pending(self):
        """Filings saved as 'new' that steps 9-10 haven't handled yet (oldest first)."""
        return self.db.execute(
            "SELECT * FROM filings WHERE status = 'new' ORDER BY published, id").fetchall()

    def mark_done(self, filing_id: str):
        self.db.execute("UPDATE filings SET status = 'done' WHERE id = ?", (filing_id,))
        self.db.commit()

    def count_by_status(self):
        return dict(self.db.execute("SELECT status, COUNT(*) FROM filings GROUP BY status").fetchall())
