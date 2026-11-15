from app.watchlist import Watchlist, normalise

WATCH = Watchlist.from_csv("watchlist.csv")


def test_ten_companies():
    assert len(WATCH) == 10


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
