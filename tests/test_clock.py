from datetime import datetime, timedelta

from app import clock, reader

REAL = open("samples/real_feed.xml", "rb").read()
NOW = datetime(2026, 11, 15, 18, 30, 0, tzinfo=clock.INDIA)


def filing(time_text):
    return reader.Filing("Test Co", "", "none", "", "", time_text)


def test_nse_time_gets_india_zone():
    t = clock.parse_nse_time("15-Nov-2026 18:02:12")
    assert t == datetime(2026, 11, 15, 18, 2, 12, tzinfo=clock.INDIA)
    assert t.utcoffset() == timedelta(hours=5, minutes=30)


def test_same_moment_in_london_is_five_and_a_half_hours_earlier():
    t = clock.parse_nse_time("15-Nov-2026 16:38:15")
    assert t.astimezone(clock.ZoneInfo("UTC")).strftime("%H:%M") == "11:08"


def test_month_case_and_single_digit_day():
    assert clock.parse_nse_time("5-NOV-2026 09:00:00").day == 5
    assert clock.parse_nse_time("01-jan-2027 00:00:01").month == 1


def test_unreadable_times():
    for bad in ["", "yesterday", "2026-11-15 18:02:12", "15-Xyz-2026 18:02:12",
                "31-Feb-2026 10:00:00", "15-Nov-2026 25:00:00"]:
        assert clock.parse_nse_time(bad) is None, bad


def test_good_time_has_no_problem():
    f = clock.apply_india_time([filing("15-Nov-2026 18:02:12")], now=NOW, log=lambda m: None)[0]
    assert f.published.hour == 18 and f.time_problem == ""


def test_unreadable_time_is_flagged_not_crashed():
    messages = []
    f = clock.apply_india_time([filing("garbage")], now=NOW, log=messages.append)[0]
    assert f.published is None and f.time_problem == "time unknown"
    assert "Could not read" in messages[0]


def test_future_time_is_flagged():
    f = clock.apply_india_time([filing("16-Nov-2026 09:00:00")], now=NOW, log=lambda m: None)[0]
    assert f.time_problem == "time in the future"


def test_a_few_minutes_ahead_is_allowed():
    f = clock.apply_india_time([filing("15-Nov-2026 18:35:00")], now=NOW, log=lambda m: None)[0]
    assert f.time_problem == ""


def test_every_time_in_the_real_feed_is_readable():
    filings = clock.apply_india_time(reader.read_filings(REAL), now=NOW, log=lambda m: None)
    assert all(f.published is not None for f in filings)
    assert all(f.time_problem == "" for f in filings)
