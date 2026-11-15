"""Step 10 (demo version): download the filing's file and print an alert line.

Files go to data/filings/<SYMBOL>/<file name from NSE>. We write to a
temporary ".part" file first and rename it at the end, so a half-finished
download never looks like a finished one.
"""

import os
import re
from urllib.parse import urlparse

import httpx


class DownloadError(Exception):
    pass


# What the first bytes of each file type should look like.
EXPECTED_START = {"pdf": b"%PDF", "zip": b"PK", "xml": b"<"}


def safe_file_name(link: str) -> str:
    name = os.path.basename(urlparse(link).path) or "file"
    return re.sub(r"[^A-Za-z0-9._-]", "_", name)


def download(client, link: str, link_type: str, folder: str) -> str:
    """Download one file into folder. Returns the saved path, or raises DownloadError."""
    os.makedirs(folder, exist_ok=True)
    final_path = os.path.join(folder, safe_file_name(link))
    if os.path.exists(final_path):
        return final_path  # already downloaded on an earlier try

    try:
        response = client.get(link)
    except httpx.HTTPError as error:
        raise DownloadError(f"Could not download {link}: {error!r}") from error

    if response.status_code != 200:
        raise DownloadError(f"NSE answered {response.status_code} for {link}")

    content = response.content
    if not content:
        raise DownloadError(f"Empty file from {link}")
    expected = EXPECTED_START.get(link_type)
    if expected and not content.lstrip()[:len(expected)].startswith(expected):
        raise DownloadError(f"{link} does not look like a {link_type} file (maybe an error page)")

    part_path = final_path + ".part"
    with open(part_path, "wb") as file:
        file.write(content)
    os.replace(part_path, final_path)
    return final_path
