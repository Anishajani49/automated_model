# NSE alerts pilot

Reads NSE's official announcements RSS feed, remembers what it has seen,
matches new filings to client watchlists and sends a quick alert.

Pilot scope: steps 1-10 of the system picture.

## Folders
- `app/` - the program, one small file per job
- `data/` - the database of seen filings (not saved in git)
- `samples/` - saved copies of the feed for testing without the internet
- `tests/` - checks that each part works

## Open question
NSE's written permission for commercial use of the RSS feed is still pending.
Do not send alerts to paying clients until it arrives.
