"""Step 5: set the clock to India. NSE's feed gives times like
"15-Nov-2026 18:02:12" with no time zone. We attach India time (+05:30).
"""

import re
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

INDIA = ZoneInfo("Asia/Kolkata")

# A filing can't be published in the future. We allow a few minutes because
# NSE's clock and ours may differ slightly.
FUTURE_ALLOWANCE = timedelta(minutes=10)

# We read month names ourselves instead of using strptime's %b, because %b
# depends on the computer's language settings and could fail on some machines.
MONTHS = {name: number for number, name in enumerate(
    ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"], start=1)}

NSE_TIME = re.compile(r"^(\d{1,2})-([A-Za-z]{3})-(\d{4}) (\d{2}):(\d{2}):(\d{2})$")


def now_in_india() -> datetime:
    return datetime.now(INDIA)


def parse_nse_time(text: str):
    """'15-Nov-2026 18:02:12' -> datetime with India time zone, or None if unreadable."""
    match = NSE_TIME.match(text.strip())
    if not match:
        return None
    day, month_name, year, hour, minute, second = match.groups()
    month = MONTHS.get(month_name.lower())
    if month is None:
        return None
    try:
        return datetime(int(year), month, int(day), int(hour), int(minute), int(second), tzinfo=INDIA)
    except ValueError:  # e.g. 31-Feb or hour 25
        return None


def apply_india_time(filings, now=None, log=print):
    """Fill in filing.published and filing.time_problem for every filing."""
    now = now or now_in_india()
    for filing in filings:
        published = parse_nse_time(filing.time_text)
        if published is None:
            filing.published, filing.time_problem = None, "time unknown"
            log(f"Could not read the time {filing.time_text!r} for {filing.company}.")
        elif published > now + FUTURE_ALLOWANCE:
            filing.published, filing.time_problem = published, "time in the future"
            log(f"Time {filing.time_text} for {filing.company} is in the future. Possible data error.")
        else:
            filing.published, filing.time_problem = published, ""
    return filings
