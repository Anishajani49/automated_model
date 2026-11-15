"""Step 1: the runner. It wakes up every few minutes and runs one check.

Run it with:  python -m app.runner
Stop it with: Ctrl+C
"""

import time
from datetime import datetime
from zoneinfo import ZoneInfo

import os

from app import clock, config, downloader, fetcher, ids, reader
from app.memory import Memory
from app.watchlist import Watchlist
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
    watchlist = Watchlist.from_csv(config.WATCHLIST_FILE)  # step 9: our 10 companies

    with Memory(config.DATABASE_FILE) as memory:          # steps 7 and 8
        saved, first_run = memory.save_new(
            filings, symbol_for=watchlist.symbol_for,
            backfill_first_run=config.BACKFILL_ON_FIRST_RUN)
        ours = sum(1 for f in saved if f.symbol)
        if first_run:
            print(f"[{now_in_india()}] First run: recorded {len(saved)} filings "
                  f"({ours} from our {len(watchlist)} companies).")
        else:
            print(f"[{now_in_india()}] New since last check: {len(saved)} "
                  f"({ours} from our {len(watchlist)} companies).")

        download_pending(memory)                         # step 10


def download_pending(memory):
    """Step 10: download each waiting filing, print an alert, then mark it done."""
    pending = memory.pending()
    if not pending:
        return
    with fetcher.make_client() as client:
        for number, row in enumerate(pending):
            if number > 0:
                time.sleep(config.PAUSE_BETWEEN_DOWNLOADS_SECONDS)  # be polite to NSE
            when = row["time_text"]
            if not row["link"]:
                memory.mark_done(row["id"])
                print(f"[{now_in_india()}] NEW: {row['symbol']} | {row['subject']} | {when} | no file to download")
                continue
            folder = os.path.join(config.DOWNLOAD_FOLDER, row["symbol"])
            try:
                path = downloader.download(client, row["link"], row["link_type"], folder)
            except downloader.DownloadError as error:
                print(f"[{now_in_india()}] Download failed, will retry next check: {error}")
                continue
            memory.mark_done(row["id"], path)
            print(f"[{now_in_india()}] NEW: {row['symbol']} | {row['subject']} | {when} | saved to {path}")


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
