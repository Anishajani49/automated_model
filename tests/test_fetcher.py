import pytest
import requests

from app import config, fetcher

SAMPLE = open("samples/announcements_sample.xml", "rb").read()


class FakeResponse:
    def __init__(self, status_code, content):
        self.status_code = status_code
        self.content = content


class FakeSession:
    """Pretends to be NSE, so tests never touch the internet."""

    def __init__(self, response=None, error=None):
        self.response, self.error, self.headers_sent = response, error, None

    def get(self, url, headers, timeout):
        self.headers_sent = headers
        if self.error:
            raise self.error
        return self.response


@pytest.fixture(autouse=True)
def use_real_mode(monkeypatch):
    monkeypatch.setattr(config, "SAMPLE_FEED_FILE", None)


def test_good_feed_comes_back():
    session = FakeSession(FakeResponse(200, SAMPLE))
    assert fetcher.fetch_feed(session) == SAMPLE


def test_we_say_who_we_are():
    session = FakeSession(FakeResponse(200, SAMPLE))
    fetcher.fetch_feed(session)
    assert session.headers_sent["User-Agent"] == config.USER_AGENT


def test_error_code_is_reported():
    session = FakeSession(FakeResponse(403, b"Access Denied"))
    with pytest.raises(fetcher.FetchError, match="403"):
        fetcher.fetch_feed(session)


def test_error_page_with_code_200_is_caught():
    session = FakeSession(FakeResponse(200, b"<html>Please try later</html>"))
    with pytest.raises(fetcher.FetchError, match="not a feed"):
        fetcher.fetch_feed(session)


def test_no_answer_is_reported():
    session = FakeSession(error=requests.Timeout("timed out"))
    with pytest.raises(fetcher.FetchError, match="Could not reach NSE"):
        fetcher.fetch_feed(session)


def test_sample_file_mode(monkeypatch):
    monkeypatch.setattr(config, "SAMPLE_FEED_FILE", "samples/announcements_sample.xml")
    assert fetcher.fetch_feed() == SAMPLE
