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


def test_two_separate_time_limits_are_sent():
    seen = {}

    class RecordingSession(FakeSession):
        def get(self, url, headers, timeout):
            seen["timeout"] = timeout
            return FakeResponse(200, SAMPLE)

    fetcher.fetch_feed(RecordingSession())
    assert seen["timeout"] == (config.CONNECT_TIMEOUT_SECONDS, config.READ_TIMEOUT_SECONDS)


def test_nse_never_picks_up():
    session = FakeSession(error=requests.ConnectTimeout("no answer"))
    with pytest.raises(fetcher.FetchError, match="CONNECT TIMEOUT"):
        fetcher.fetch_feed(session)


def test_nse_picks_up_but_sends_nothing():
    session = FakeSession(error=requests.ReadTimeout("read timed out"))
    with pytest.raises(fetcher.FetchError, match="READ TIMEOUT.*non-browser"):
        fetcher.fetch_feed(session)


def test_nse_hangs_up_on_us():
    error = requests.ConnectionError("Connection aborted. ConnectionResetError: reset by peer")
    with pytest.raises(fetcher.FetchError, match="CONNECTION CLOSED"):
        fetcher.fetch_feed(FakeSession(error=error))


def test_other_network_problem():
    error = requests.ConnectionError("Name or service not known")
    with pytest.raises(fetcher.FetchError, match="Could not reach NSE"):
        fetcher.fetch_feed(FakeSession(error=error))


def test_sample_file_mode(monkeypatch):
    monkeypatch.setattr(config, "SAMPLE_FEED_FILE", "samples/announcements_sample.xml")
    assert fetcher.fetch_feed() == SAMPLE
