# All the settings live here, so you change them in one place.

# How long to wait between checks of the NSE feed, in minutes.
CHECK_EVERY_MINUTES = 15

# NSE's official announcements feed.
FEED_URL = "https://nsearchives.nseindia.com/content/RSS/Online_announcements.xml"

# How we introduce ourselves to NSE. Put your real company name and email here.
USER_AGENT = "NSEAlertPilot/0.1 (contact: your-email@example.com)"

# Give up if NSE has not answered within this many seconds.
TIMEOUT_SECONDS = 30

# Testing without the internet: set this to a saved feed file, for example
# "samples/announcements_sample.xml". Leave it as None to use the real feed.
SAMPLE_FEED_FILE = None
