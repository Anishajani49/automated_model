from app.watchlist import Watchlist, normalise

WATCH = Watchlist.from_csv("watchlist.csv")


def test_all_fifty_companies():
    assert len(WATCH) == 50


def test_matches_ignore_capitals_dots_and_spaces():
    assert WATCH.symbol_for("Hindalco Industries Limited") == "HINDALCO"
    assert WATCH.symbol_for("HINDALCO INDUSTRIES LIMITED") == "HINDALCO"
    assert WATCH.symbol_for("  Hindalco   Industries Limited ") == "HINDALCO"
    assert WATCH.symbol_for("Infosys Ltd.") == "INFY"
    assert WATCH.symbol_for("Larsen & Toubro Limited") == "LT"


def test_other_companies_do_not_match():
    assert WATCH.symbol_for("TVS Electronics Limited") is None
    assert WATCH.symbol_for("HDFC Bank") is None          # partial names do not count
    assert WATCH.symbol_for("SBI Gold ETF") is None


def test_normalise():
    assert normalise("ITC Ltd.") == "itc limited"


def test_awkward_nifty_names():
    assert WATCH.symbol_for("Dr. Reddy's Laboratories Limited") == "DRREDDY"
    assert WATCH.symbol_for("Dr Reddy\u2019s Laboratories Limited") == "DRREDDY"   # curly apostrophe
    assert WATCH.symbol_for("Larsen and Toubro Limited") == "LT"
    assert WATCH.symbol_for("Mahindra & Mahindra Limited") == "M&M"
    assert WATCH.symbol_for("Nestl\u00e9 India Limited") == "NESTLEIND"
    assert WATCH.symbol_for("State Bank of India") == "SBIN"
    assert WATCH.symbol_for("BSE Limited") == "BSE"
