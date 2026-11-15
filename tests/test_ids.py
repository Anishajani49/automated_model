from app import ids, reader

REAL = open("samples/real_feed.xml", "rb").read()


def filing(company="X Ltd", link="", time_text="15-Nov-2026 10:00:00", subject="Press Release"):
    return reader.Filing(company, link, reader.link_type_of(link), subject, "", time_text)


def test_id_from_link_uses_folder_and_file_name():
    f = filing(link="https://nsearchives.nseindia.com/corporate/TVSELECT_15112026180153_Reg.pdf")
    assert ids.make_id(f) == "link:/corporate/TVSELECT_15112026180153_Reg.pdf"


def test_same_file_name_in_different_folders_gets_different_ids():
    a = filing(link="https://nsearchives.nseindia.com/corporate/A.xml")
    b = filing(link="https://nsearchives.nseindia.com/corporate/xbrl/A.xml")
    assert ids.make_id(a) != ids.make_id(b)


def test_id_ignores_the_part_after_question_mark():
    a = filing(link="https://nsearchives.nseindia.com/corporate/A.pdf")
    b = filing(link="https://nsearchives.nseindia.com/corporate/A.pdf?x=1")
    assert ids.make_id(a) == ids.make_id(b)


def test_id_without_link():
    f = filing(company="SBI Gold ETF", time_text="15-Nov-2026 17:05:00", subject="Declaration of NAV")
    assert ids.make_id(f) == "nolink:SBI Gold ETF|15-Nov-2026 17:05:00|Declaration of NAV"


def test_same_fund_on_different_days_gets_different_ids():
    a = filing(company="SBI Gold ETF", time_text="15-Nov-2026 17:05:00")
    b = filing(company="SBI Gold ETF", time_text="16-Nov-2026 17:05:00")
    assert ids.make_id(a) != ids.make_id(b)


def test_same_id_is_made_every_time():
    f = filing(link="https://nsearchives.nseindia.com/corporate/A.pdf")
    assert ids.make_id(f) == ids.make_id(f)


def test_duplicate_in_one_feed_is_kept_once_and_logged():
    a = filing(link="https://nsearchives.nseindia.com/corporate/A.pdf")
    b = filing(link="https://nsearchives.nseindia.com/corporate/A.pdf")
    messages = []
    result = ids.assign_ids([a, b], log=messages.append)
    assert len(result) == 1 and "listed twice" in messages[0]


def test_every_filing_in_the_real_feed_gets_a_unique_id():
    filings = ids.assign_ids(reader.read_filings(REAL), log=lambda m: None)
    assert len(filings) == 136
    assert len({f.id for f in filings}) == 136
    assert sum(f.id.startswith("nolink:") for f in filings) == 47
