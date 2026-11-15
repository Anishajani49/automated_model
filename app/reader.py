"""Step 3: open the list. Turns the feed file into a list of separate filings.

The reader only reads. It does not throw away noise like NAV declarations;
filtering is a later step, so nothing is lost before it is stored.
"""

import xml.etree.ElementTree as ET
from collections import Counter
from dataclasses import dataclass
from datetime import datetime
from typing import Optional
from urllib.parse import urlparse

SUBJECT_MARKER = "|SUBJECT:"
KNOWN_LINK_TYPES = {"pdf", "xml", "zip"}


class ReadError(Exception):
    """The whole feed could not be read."""


@dataclass
class Filing:
    company: str     # from <title>
    link: str        # PDF/XML/ZIP address, or "" if there is none
    link_type: str   # "pdf", "xml", "zip", "none" or "other"
    subject: str     # text after |SUBJECT:, e.g. "Press Release"
    summary: str     # the description without the |SUBJECT: part
    time_text: str   # raw time from NSE, e.g. "15-Nov-2026 18:02:12"
    # Filled in by step 5 (app/clock.py):
    published: Optional[datetime] = None   # the same time, with India time zone attached
    time_problem: str = ""                 # "", "time unknown" or "time in the future"
    # Filled in by step 6 (app/ids.py):
    id: str = ""                           # a name for this filing that never repeats
    # Kept for audits: the item exactly as NSE sent it
    raw_xml: str = ""
    # Filled in by step 8 (app/memory.py):
    symbol: Optional[str] = None           # set if it is one of our watched companies
    status: str = ""


def link_type_of(link: str) -> str:
    if not link:
        return "none"
    path = urlparse(link).path.lower()
    ending = path.rsplit(".", 1)[-1] if "." in path.rsplit("/", 1)[-1] else ""
    return ending if ending in KNOWN_LINK_TYPES else "other"


def split_description(description: str):
    """'Some text |SUBJECT: Press Release' -> ('Some text', 'Press Release')."""
    if SUBJECT_MARKER in description:
        summary, subject = description.rsplit(SUBJECT_MARKER, 1)
        return summary.strip(), subject.strip()
    return description.strip(), ""


def read_one(item):
    """Turn one <item> into a Filing. Returns None if a must-have field is missing."""
    company = (item.findtext("title") or "").strip()
    time_text = (item.findtext("pubDate") or "").strip()
    if not company or not time_text:
        return None

    link = (item.findtext("link") or "").strip()
    summary, subject = split_description(item.findtext("description") or "")
    filing = Filing(company, link, link_type_of(link), subject, summary, time_text)
    filing.raw_xml = ET.tostring(item, encoding="unicode")
    return filing


def read_filings(content: bytes, log=print):
    """Return all good filings in the feed. Broken ones are skipped and logged."""
    try:
        root = ET.fromstring(content)
    except ET.ParseError as error:
        raise ReadError(f"The feed is not valid XML: {error}") from error

    filings = []
    for number, item in enumerate(root.iter("item"), start=1):
        filing = read_one(item)
        if filing is None:
            log(f"Skipped item {number}: missing company name or time.")
            continue
        filings.append(filing)
    return filings


def describe(filings) -> str:
    """A one-line count, e.g. '136 filings: 72 pdf, 16 xml, 1 zip, 47 none'."""
    counts = Counter(f.link_type for f in filings)
    parts = [f"{counts[t]} {t}" for t in ("pdf", "xml", "zip", "none", "other") if counts[t]]
    return f"{len(filings)} filings: " + ", ".join(parts) if filings else "0 filings"
