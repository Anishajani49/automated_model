import os

import httpx
import pytest

from app import downloader

PDF = b"%PDF-1.7\nfake pdf body"


class FakeResponse:
    def __init__(self, status_code, content):
        self.status_code, self.content = status_code, content


class FakeClient:
    def __init__(self, response=None, error=None):
        self.response, self.error, self.calls = response, error, 0

    def get(self, url):
        self.calls += 1
        if self.error:
            raise self.error
        return self.response


def test_saves_pdf_in_symbol_folder(tmp_path):
    folder = str(tmp_path / "HINDALCO")
    path = downloader.download(FakeClient(FakeResponse(200, PDF)),
                               "https://nsearchives.nseindia.com/corporate/HINDALCOIND_1.pdf", "pdf", folder)
    assert path == os.path.join(folder, "HINDALCOIND_1.pdf")
    assert open(path, "rb").read() == PDF
    assert not os.path.exists(path + ".part")


def test_error_page_instead_of_pdf_is_refused(tmp_path):
    with pytest.raises(downloader.DownloadError, match="does not look like a pdf"):
        downloader.download(FakeClient(FakeResponse(200, b"<html>Access Denied</html>")),
                            "https://x/corporate/A.pdf", "pdf", str(tmp_path))
    assert os.listdir(tmp_path) == []          # nothing half-saved


def test_bad_status_and_network_errors(tmp_path):
    with pytest.raises(downloader.DownloadError, match="404"):
        downloader.download(FakeClient(FakeResponse(404, b"")), "https://x/A.pdf", "pdf", str(tmp_path))
    with pytest.raises(downloader.DownloadError, match="Could not download"):
        downloader.download(FakeClient(error=httpx.ReadTimeout("slow")), "https://x/A.pdf", "pdf", str(tmp_path))


def test_already_downloaded_file_is_not_fetched_again(tmp_path):
    client = FakeClient(FakeResponse(200, PDF))
    downloader.download(client, "https://x/corporate/A.pdf", "pdf", str(tmp_path))
    downloader.download(client, "https://x/corporate/A.pdf", "pdf", str(tmp_path))
    assert client.calls == 1


def test_xml_and_zip_checks(tmp_path):
    downloader.download(FakeClient(FakeResponse(200, b"<?xml version='1.0'?><a/>")), "https://x/a.xml", "xml", str(tmp_path))
    downloader.download(FakeClient(FakeResponse(200, b"PK\x03\x04zip")), "https://x/a.zip", "zip", str(tmp_path))


def test_strange_characters_in_file_name_are_made_safe():
    assert downloader.safe_file_name("https://x/corporate/a b&c.pdf") == "a_b_c.pdf"
