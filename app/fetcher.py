"""Step 2: ask NSE for the list. Downloads the feed and checks it looks right.

We use httpx with HTTP/2 and our real name. On 15 Nov 2026 NSE answered this
in about 0.1s, while the older `requests` library got no answer at all.
"""

import httpx

from app import config


class FetchError(Exception):
    """Something went wrong while getting the feed."""


def looks_like_a_feed(content: bytes) -> bool:
    start = content[:500].lower()
    return b"<rss" in start or b"<?xml" in start


def make_client() -> httpx.Client:
    """A connection to NSE with our honest name and our two time limits."""
    return httpx.Client(
        http2=True,
        headers={"User-Agent": config.USER_AGENT},
        timeout=httpx.Timeout(config.READ_TIMEOUT_SECONDS, connect=config.CONNECT_TIMEOUT_SECONDS),
    )


def fetch_feed(client=None) -> bytes:
    """Return the feed as raw bytes, or raise FetchError."""

    # Testing mode: read a saved file instead of going to NSE.
    if config.SAMPLE_FEED_FILE:
        with open(config.SAMPLE_FEED_FILE, "rb") as file:
            content = file.read()
        if not looks_like_a_feed(content):
            raise FetchError("The sample file is not a feed")
        return content

    own_client = client is None
    client = client or make_client()
    try:
        response = client.get(config.FEED_URL)
    except httpx.ConnectTimeout as error:
        raise FetchError(
            f"CONNECT TIMEOUT: NSE did not pick up within {config.CONNECT_TIMEOUT_SECONDS}s. "
            "Usually an internet or NSE outage. "
            f"Details: {error!r}"
        ) from error
    except httpx.ReadTimeout as error:
        raise FetchError(
            f"READ TIMEOUT: NSE picked up but sent nothing for {config.READ_TIMEOUT_SECONDS}s. "
            "This is the pattern seen when NSE ignores non-browser programs. "
            f"Details: {error!r}"
        ) from error
    except (httpx.RemoteProtocolError, httpx.ReadError) as error:
        raise FetchError(
            "CONNECTION CLOSED: NSE hung up on us. "
            "Seen when NSE rejects our user agent (for example one with an email or link). "
            f"Details: {error!r}"
        ) from error
    except httpx.HTTPError as error:
        raise FetchError(f"Could not reach NSE: {error}") from error
    finally:
        if own_client:
            client.close()

    if response.status_code != 200:
        raise FetchError(f"NSE answered with code {response.status_code}, not 200")

    if not looks_like_a_feed(response.content):
        raise FetchError("NSE sent something that is not a feed, maybe an error page")

    return response.content
