import pytest

from app import reader

REAL = open("samples/real_feed.xml", "rb").read()  # saved from NSE on 15 Nov 2026


def wrap(items_xml: str) -> bytes:
    return f"<rss><channel>{items_xml}</channel></rss>".encode()


# ---- against NSE's real feed ----

def test_reads_every_filing_in_the_real_feed():
    filings = reader.read_filings(REAL)
    assert len(filings) == 136
    assert reader.describe(filings) == "136 filings: 72 pdf, 16 xml, 1 zip, 47 none"


def test_real_filing_fields():
    first = reader.read_filings(REAL)[0]
    assert first.company == "TVS Electronics Limited"
    assert first.link_type == "pdf"
    assert first.subject == "Copy of Newspaper Publication"
    assert "|SUBJECT:" not in first.summary
    assert first.time_text == "15-Nov-2026 18:02:12"


def test_every_real_filing_has_a_subject():
    assert all(f.subject for f in reader.read_filings(REAL))


def test_nav_filings_have_no_link():
    navs = [f for f in reader.read_filings(REAL) if f.subject == "Declaration of NAV"]
    assert navs and all(f.link == "" and f.link_type == "none" for f in navs)


# ---- hand-made awkward cases ----

def test_broken_item_is_skipped_and_logged():
    feed = wrap(
        "<item><title>Good Co</title><pubDate>15-Nov-2026 10:00:00</pubDate></item>"
        "<item><title></title><pubDate>15-Nov-2026 10:01:00</pubDate></item>"
    )
    messages = []
    filings = reader.read_filings(feed, log=messages.append)
    assert [f.company for f in filings] == ["Good Co"]
    assert "Skipped item 2" in messages[0]


def test_description_without_subject():
    feed = wrap("<item><title>X Ltd</title><description>Just text</description>"
                "<pubDate>15-Nov-2026 10:00:00</pubDate></item>")
    filing = reader.read_filings(feed)[0]
    assert filing.subject == "" and filing.summary == "Just text"


def test_link_types():
    assert reader.link_type_of("") == "none"
    assert reader.link_type_of("https://x/a/FILE_1.PDF") == "pdf"
    assert reader.link_type_of("https://x/a/file.pdf?download=1") == "pdf"
    assert reader.link_type_of("https://x/a/data.xml") == "xml"
    assert reader.link_type_of("https://x/a/pack.zip") == "zip"
    assert reader.link_type_of("https://x/a/page.html") == "other"
    assert reader.link_type_of("https://x/no.dot/page") == "other"


def test_not_xml_at_all():
    with pytest.raises(reader.ReadError, match="not valid XML"):
        reader.read_filings(b"<html><body>Oops")


def test_empty_feed():
    assert reader.read_filings(wrap("")) == []
    assert reader.describe([]) == "0 filings"
