"""Step 1: the runner. It wakes up every few minutes and runs one check.

Run it with:  python -m app.runner
Stop it with: Ctrl+C
"""

import time
from datetime import datetime
from zoneinfo import ZoneInfo

from app import clock, config, fetcher, ids, reader
from app.memory import Memory
from app.config import CHECK_EVERY_MINUTES

INDIA = ZoneInfo("Asia/Kolkata")


def now_in_india():
    return datetime.now(INDIA).strftime("%d-%b-%Y %H:%M:%S")


def run_one_check():
    print(f"[{now_in_india()}] Checking the NSE feed...")
    content = fetcher.fetch_feed()                      # step 2
    print(f"[{now_in_india()}] Got the feed: {len(content):,} bytes.")
    filings = reader.read_filings(content)              # step 3
    print(f"[{now_in_india()}] {reader.describe(filings)}")
    clock.apply_india_time(filings)                     # step 5
    problems = sum(1 for f in filings if f.time_problem)
    times = [f.published for f in filings if f.published]
    if times:
        print(f"[{now_in_india()}] Times read as India time. Newest filing: "
              f"{max(times):%d-%b-%Y %H:%M:%S %z}. Time problems: {problems}.")
    filings = ids.assign_ids(filings)                    # step 6
    print(f"[{now_in_india()}] Gave IDs to {len(filings)} filings.")
    with Memory(config.DATABASE_FILE) as memory:          # steps 7 and 8
        saved, status = memory.save_new(filings)
        if status == "baseline":
            print(f"[{now_in_india()}] First run: recorded {len(saved)} filings as a baseline. "
                  "These will not be alerted.")
        else:
            print(f"[{now_in_india()}] New since last check: {len(saved)}. "
                  f"Waiting to be handled: {len(memory.pending())}.")
    # Steps 9 and 10 will be added here.


def main(max_cycles=None, wait_seconds=None):
    if wait_seconds is None:
        wait_seconds = CHECK_EVERY_MINUTES * 60

    print(f"Started. Checking every {CHECK_EVERY_MINUTES} minutes. Press Ctrl+C to stop.")
    cycles = 0
    try:
        while True:
            try:
                run_one_check()
            except Exception as error:
                print(f"[{now_in_india()}] This check failed: {str(error).rstrip('.')}. Will try again next time.")

            cycles += 1
            if max_cycles is not None and cycles >= max_cycles:
                break
            time.sleep(wait_seconds)
    except KeyboardInterrupt:
        print("\nStopped by you. Goodbye.")


if __name__ == "__main__":
    main()
