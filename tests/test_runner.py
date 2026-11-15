import os

import pytest

from app import config, fetcher, runner


class FakeResponse:
    def __init__(self, status_code, content):
        self.status_code, self.content = status_code, content


class FakeNSE:
    """Pretends to be NSE's file server: returns a small PDF or XML for any link."""
    def __init__(self):
        self.urls = []

    def get(self, url):
        self.urls.append(url)
        return FakeResponse(200, b"<?xml version='1.0'?><x/>" if url.endswith(".xml") else b"%PDF-1.7 fake")

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        pass


@pytest.fixture(autouse=True)
def safe_settings(monkeypatch, tmp_path):
    monkeypatch.setattr(config, "SAMPLE_FEED_FILE", "samples/real_feed.xml")
    monkeypatch.setattr(config, "DATABASE_FILE", str(tmp_path / "test.db"))   # never touch the real memory
    monkeypatch.setattr(config, "DOWNLOAD_FOLDER", str(tmp_path / "filings"))
    monkeypatch.setattr(config, "PAUSE_BETWEEN_DOWNLOADS_SECONDS", 0)


@pytest.fixture
def fake_nse(monkeypatch):
    nse = FakeNSE()
    monkeypatch.setattr(fetcher, "make_client", lambda: nse)
    return nse


def test_backfill_downloads_todays_hindalco_filings_once(capsys, fake_nse, tmp_path):
    runner.main(max_cycles=2, wait_seconds=0)
    printed = capsys.readouterr().out
    assert "First run: recorded 136 filings (2 from our 50 companies)" in printed
    assert printed.count("NEW: HINDALCO") == 2
    assert "New since last check: 0" in printed
    assert sorted(os.listdir(tmp_path / "filings" / "HINDALCO")) == [
        "HINDALCOIND_15112026101130_Cessation_of_WOS_signed.pdf",
        "REG30_Restructuring_1230_WebXMLFile_20261115_102209381.xml",
    ]
    assert len(fake_nse.urls) == 2                     # nothing downloaded twice


def test_without_backfill_first_run_downloads_nothing(capsys, fake_nse, monkeypatch):
    monkeypatch.setattr(config, "BACKFILL_ON_FIRST_RUN", False)
    runner.main(max_cycles=1, wait_seconds=0)
    assert fake_nse.urls == []


def test_one_failed_check_does_not_stop_the_runner(capsys, monkeypatch):
    calls = []

    def sometimes_fails():
        calls.append(1)
        if len(calls) == 1:
            raise RuntimeError("NSE did not answer")

    monkeypatch.setattr(runner, "run_one_check", sometimes_fails)
    runner.main(max_cycles=2, wait_seconds=0)
    assert len(calls) == 2
    assert "This check failed" in capsys.readouterr().out
