"""Step 6: make an ID for each filing - a name that never repeats, so next
time we see the same filing we can recognise it.

- With a link:    "link:" + the file's address on NSE's server, e.g.
                  link:/corporate/TVSELECT_15112026180153_Reg_30_Newspaper_sd.pdf
  We use the folder AND file name (not just the file name) because NSE keeps
  files in different folders (/corporate, /corporate/xbrl, /content/debt/WDM).
- Without a link: "nolink:" + company | time | subject. These are mostly
  mutual fund NAV declarations.
"""

from urllib.parse import urlparse


def make_id(filing) -> str:
    if filing.link:
        path = urlparse(filing.link).path
        if path:
            return "link:" + path
    return "nolink:" + "|".join([filing.company, filing.time_text, filing.subject])


def assign_ids(filings, log=print):
    """Give every filing an ID. If the same ID appears twice in one feed,
    keep the first and drop the copy (it is the same filing listed twice)."""
    seen_in_this_feed = set()
    unique = []
    for filing in filings:
        filing.id = make_id(filing)
        if filing.id in seen_in_this_feed:
            log(f"Same filing listed twice in this feed, keeping one: {filing.id}")
            continue
        seen_in_this_feed.add(filing.id)
        unique.append(filing)
    return unique
