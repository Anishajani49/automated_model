"""Step 2: ask NSE for the list. Downloads the feed and checks it looks right."""

import requests

from app import config


class FetchError(Exception):
    """Something went wrong while getting the feed."""


def looks_like_a_feed(content: bytes) -> bool:
    start = content[:500].lower()
    return b"<rss" in start or b"<?xml" in start


def fetch_feed(session=None) -> bytes:
    """Return the feed as raw bytes, or raise FetchError."""

    # Testing mode: read a saved file instead of going to NSE.
    if config.SAMPLE_FEED_FILE:
        with open(config.SAMPLE_FEED_FILE, "rb") as file:
            content = file.read()
        if not looks_like_a_feed(content):
            raise FetchError("The sample file is not a feed.")
        return content

    session = session or requests.Session()
    try:
        response = session.get(
            config.FEED_URL,
            headers={"User-Agent": config.USER_AGENT},
            timeout=(config.CONNECT_TIMEOUT_SECONDS, config.READ_TIMEOUT_SECONDS),
        )
    except requests.ConnectTimeout as error:
        raise FetchError(
            f"CONNECT TIMEOUT: NSE did not pick up within {config.CONNECT_TIMEOUT_SECONDS}s. "
            "Usually an internet or NSE outage."
        ) from error
    except requests.ReadTimeout as error:
        raise FetchError(
            f"READ TIMEOUT: NSE picked up but sent nothing for {config.READ_TIMEOUT_SECONDS}s. "
            "This is the pattern seen when NSE ignores non-browser programs."
        ) from error
    except requests.ConnectionError as error:
        if "reset" in str(error).lower() or "aborted" in str(error).lower():
            raise FetchError(
                "CONNECTION CLOSED: NSE hung up on us. "
                "This is the other pattern seen when NSE blocks non-browser programs."
            ) from error
        raise FetchError(f"Could not reach NSE: {error}") from error
    except requests.RequestException as error:
        raise FetchError(f"Could not reach NSE: {error}") from error

    if response.status_code != 200:
        raise FetchError(f"NSE answered with code {response.status_code}, not 200.")

    if not looks_like_a_feed(response.content):
        raise FetchError("NSE sent something that is not a feed, maybe an error page.")

    return response.content
