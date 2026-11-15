import httpx
import pytest

from app import config, fetcher

SAMPLE = open("samples/announcements_sample.xml", "rb").read()


class FakeResponse:
    def __init__(self, status_code, content):
        self.status_code = status_code
        self.content = content


class FakeClient:
    """Pretends to be NSE, so tests never touch the internet."""

    def __init__(self, response=None, error=None):
        self.response, self.error = response, error

    def get(self, url):
        if self.error:
            raise self.error
        return self.response


@pytest.fixture(autouse=True)
def use_real_mode(monkeypatch):
    monkeypatch.setattr(config, "SAMPLE_FEED_FILE", None)


def test_good_feed_comes_back():
    assert fetcher.fetch_feed(FakeClient(FakeResponse(200, SAMPLE))) == SAMPLE


def test_client_uses_our_name_http2_and_both_time_limits():
    with fetcher.make_client() as client:
        assert client.headers["User-Agent"] == config.USER_AGENT
        assert client.timeout.connect == config.CONNECT_TIMEOUT_SECONDS
        assert client.timeout.read == config.READ_TIMEOUT_SECONDS
        assert client._transport._pool._http2 is True


def test_error_code_is_reported():
    with pytest.raises(fetcher.FetchError, match="403"):
        fetcher.fetch_feed(FakeClient(FakeResponse(403, b"Access Denied")))


def test_error_page_with_code_200_is_caught():
    with pytest.raises(fetcher.FetchError, match="not a feed"):
        fetcher.fetch_feed(FakeClient(FakeResponse(200, b"<html>Please try later</html>")))


def test_nse_never_picks_up():
    with pytest.raises(fetcher.FetchError, match="CONNECT TIMEOUT"):
        fetcher.fetch_feed(FakeClient(error=httpx.ConnectTimeout("no answer")))


def test_nse_picks_up_but_sends_nothing():
    with pytest.raises(fetcher.FetchError, match="READ TIMEOUT.*non-browser"):
        fetcher.fetch_feed(FakeClient(error=httpx.ReadTimeout("read timed out")))


def test_nse_hangs_up_on_us():
    with pytest.raises(fetcher.FetchError, match="CONNECTION CLOSED"):
        fetcher.fetch_feed(FakeClient(error=httpx.RemoteProtocolError("peer closed connection")))


def test_other_network_problem():
    with pytest.raises(fetcher.FetchError, match="Could not reach NSE"):
        fetcher.fetch_feed(FakeClient(error=httpx.ConnectError("Name or service not known")))


def test_sample_file_mode(monkeypatch):
    monkeypatch.setattr(config, "SAMPLE_FEED_FILE", "samples/announcements_sample.xml")
    assert fetcher.fetch_feed() == SAMPLE
