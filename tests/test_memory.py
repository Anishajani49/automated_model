from datetime import datetime

import pytest

from app import clock, ids, reader
from app.memory import Memory
from app.watchlist import Watchlist

REAL = open("samples/real_feed.xml", "rb").read()
NOW = datetime(2026, 11, 15, 18, 30, tzinfo=clock.INDIA)
WATCH = Watchlist.from_csv("watchlist.csv")


def real_filings():
    filings = reader.read_filings(REAL)
    clock.apply_india_time(filings, now=NOW, log=lambda m: None)
    return ids.assign_ids(filings, log=lambda m: None)


def one(company="Infosys Limited", link="https://nsearchives.nseindia.com/corporate/INFY_1.pdf"):
    f = reader.Filing(company, link, reader.link_type_of(link), "Press Release", "text", "15-Nov-2026 18:20:00")
    clock.apply_india_time([f], now=NOW, log=lambda m: None)
    return ids.assign_ids([f], log=lambda m: None)[0]


@pytest.fixture
def memory(tmp_path):
    with Memory(str(tmp_path / "test.db")) as m:
        yield m


def test_first_run_without_backfill_is_a_silent_baseline(memory):
    saved, first_run = memory.save_new(real_filings(), now=NOW, symbol_for=WATCH.symbol_for)
    assert first_run and len(saved) == 136
    assert memory.pending() == []
    assert memory.count_by_status() == {"baseline": 136}


def test_first_run_with_backfill_queues_only_our_companies(memory):
    memory.save_new(real_filings(), now=NOW, symbol_for=WATCH.symbol_for, backfill_first_run=True)
    assert memory.count_by_status() == {"baseline": 134, "new": 2}
    assert {r["symbol"] for r in memory.pending()} == {"HINDALCO"}


def test_second_run_with_same_feed_finds_nothing_new(memory):
    memory.save_new(real_filings(), now=NOW, symbol_for=WATCH.symbol_for)
    saved, first_run = memory.save_new(real_filings(), now=NOW, symbol_for=WATCH.symbol_for)
    assert saved == [] and not first_run


def test_later_filings_are_new_if_ours_and_skipped_if_not(memory):
    memory.save_new(real_filings(), now=NOW, symbol_for=WATCH.symbol_for)
    ours, other = one(), one(company="Some Other Limited", link="https://nsearchives.nseindia.com/corporate/X_1.pdf")
    memory.save_new([ours, other], now=NOW, symbol_for=WATCH.symbol_for)
    assert [r["symbol"] for r in memory.pending()] == ["INFY"]
    assert memory.count_by_status()["skipped"] == 1


def test_everything_is_stored_including_raw_xml(memory):
    memory.save_new(real_filings(), now=NOW, symbol_for=WATCH.symbol_for)
    memory.save_new([one()], now=NOW, symbol_for=WATCH.symbol_for)
    row = memory.pending()[0]
    assert row["subject"] == "Press Release" and row["symbol"] == "INFY"
    assert row["published"] == "2026-11-15T18:20:00+05:30"
    first = memory.db.execute("SELECT raw_xml FROM filings WHERE company='TVS Electronics Limited'").fetchone()
    assert first["raw_xml"].startswith("<item>") and "|SUBJECT:" in first["raw_xml"]


def test_crash_before_download_means_retry_not_loss(tmp_path):
    path = str(tmp_path / "crash.db")
    with Memory(path) as m:
        m.save_new(real_filings(), now=NOW, symbol_for=WATCH.symbol_for)
        m.save_new([one()], now=NOW, symbol_for=WATCH.symbol_for)
        # ...program crashes here, before downloading...
    with Memory(path) as m:                            # program restarts
        assert [r["symbol"] for r in m.pending()] == ["INFY"]
        m.mark_done(one().id, "data/filings/INFY/INFY_1.pdf")
        assert m.pending() == []
        saved, _ = m.save_new([one()], now=NOW, symbol_for=WATCH.symbol_for)
        assert saved == []                             # never handled twice


def test_old_database_gets_new_columns(tmp_path):
    import sqlite3
    path = str(tmp_path / "old.db")
    old = sqlite3.connect(path)
    old.execute("CREATE TABLE filings (id TEXT PRIMARY KEY, company TEXT NOT NULL, link TEXT, link_type TEXT,"
                " subject TEXT, summary TEXT, time_text TEXT, published TEXT, time_problem TEXT,"
                " raw_xml TEXT, first_seen TEXT NOT NULL, status TEXT NOT NULL)")
    old.commit(); old.close()
    with Memory(path) as m:
        m.save_new([one()], now=NOW, symbol_for=WATCH.symbol_for)
        assert m.has_seen(one().id)
