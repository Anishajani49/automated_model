# All the settings live here, so you change them in one place.

# How long to wait between checks of the NSE feed, in minutes.
CHECK_EVERY_MINUTES = 15

# NSE's official announcements feed.
FEED_URL = "https://nsearchives.nseindia.com/content/RSS/Online_announcements.xml"

# How we introduce ourselves to NSE: our program's real name, not a browser.
# Do NOT add an email or web link: on 15 Nov 2026 NSE's firewall rejected
# user agents containing either (RemoteProtocolError / StreamReset).
# Our contact details go in the permission email to NSE instead.
USER_AGENT = "NSEAlertPilot/0.1"

# Two time limits, in seconds.
# CONNECT: how long to wait for NSE to pick up at all.
# READ: once connected, how long to wait for the file to arrive.
# A normal answer takes well under 1 second, so hitting either limit is a warning sign.
CONNECT_TIMEOUT_SECONDS = 10
READ_TIMEOUT_SECONDS = 30

# Testing without the internet: set this to a saved feed file, for example
# "samples/announcements_sample.xml". Leave it as None to use the real feed.
SAMPLE_FEED_FILE = None

# The program's memory (steps 7 and 8). One file, created automatically.
DATABASE_FILE = "data/seen.db"

# Steps 9 and 10 (demo): the Nifty 50 companies and where their files go.
WATCHLIST_FILE = "watchlist.csv"
DOWNLOAD_FOLDER = "data/filings"
PAUSE_BETWEEN_DOWNLOADS_SECONDS = 2

# On the very first run, also download today's filings for our companies
# (instead of only recording them). Handy for a demo. Other companies are
# always just recorded.
BACKFILL_ON_FIRST_RUN = True
