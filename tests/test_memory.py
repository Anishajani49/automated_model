from datetime import datetime

import pytest

from app import clock, ids, reader
from app.memory import Memory

REAL = open("samples/real_feed.xml", "rb").read()
NOW = datetime(2026, 11, 15, 18, 30, tzinfo=clock.INDIA)


def real_filings():
    filings = reader.read_filings(REAL)
    clock.apply_india_time(filings, now=NOW, log=lambda m: None)
    return ids.assign_ids(filings, log=lambda m: None)


def one(company="New Co", link="https://nsearchives.nseindia.com/corporate/NEW_1.pdf"):
    f = reader.Filing(company, link, reader.link_type_of(link), "Press Release", "text", "15-Nov-2026 18:20:00")
    clock.apply_india_time([f], now=NOW, log=lambda m: None)
    return ids.assign_ids([f], log=lambda m: None)[0]


@pytest.fixture
def memory(tmp_path):
    with Memory(str(tmp_path / "test.db")) as m:
        yield m


def test_first_run_is_a_silent_baseline(memory):
    saved, status = memory.save_new(real_filings(), now=NOW)
    assert status == "baseline" and len(saved) == 136
    assert memory.pending() == []                      # nothing to alert
    assert memory.count_by_status() == {"baseline": 136}


def test_second_run_with_same_feed_finds_nothing_new(memory):
    memory.save_new(real_filings(), now=NOW)
    saved, status = memory.save_new(real_filings(), now=NOW)
    assert saved == []


def test_a_genuinely_new_filing_is_saved_as_new(memory):
    memory.save_new(real_filings(), now=NOW)
    saved, status = memory.save_new(real_filings() + [one()], now=NOW)
    assert status == "new" and [f.company for f in saved] == ["New Co"]
    assert [row["company"] for row in memory.pending()] == ["New Co"]


def test_has_seen(memory):
    memory.save_new([one()], now=NOW)
    assert memory.has_seen(one().id)
    assert not memory.has_seen("link:/corporate/never.pdf")


def test_everything_is_stored_including_raw_xml(memory):
    memory.save_new(real_filings(), now=NOW)
    memory.save_new([one()], now=NOW)
    row = memory.pending()[0]
    assert row["subject"] == "Press Release"
    assert row["published"] == "2026-11-15T18:20:00+05:30"
    assert row["first_seen"] == NOW.isoformat()
    first = memory.db.execute("SELECT raw_xml FROM filings WHERE company='TVS Electronics Limited'").fetchone()
    assert first["raw_xml"].startswith("<item>") and "|SUBJECT:" in first["raw_xml"]


def test_crash_before_alerting_means_retry_not_loss(tmp_path):
    path = str(tmp_path / "crash.db")
    with Memory(path) as m:
        m.save_new(real_filings(), now=NOW)
        m.save_new([one()], now=NOW)
        # ...program crashes here, before alerting...
    with Memory(path) as m:                            # program restarts
        assert [r["company"] for r in m.pending()] == ["New Co"]   # still waiting
        m.mark_done(one().id)
        assert m.pending() == []
        saved, _ = m.save_new([one()], now=NOW)
        assert saved == []                             # never alerted twice


def test_memory_survives_restart(tmp_path):
    path = str(tmp_path / "keep.db")
    with Memory(path) as m:
        m.save_new(real_filings(), now=NOW)
    with Memory(path) as m:
        assert m.has_seen(real_filings()[0].id)
        assert not m.is_empty()
