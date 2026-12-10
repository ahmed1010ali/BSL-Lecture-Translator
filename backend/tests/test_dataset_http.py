import io
import json
import urllib.error
from unittest.mock import Mock, patch

import pytest
from catalogue.http import (
    AccessBlocked,
    DownloadError,
    PublicClient,
    download,
    file_sha256,
    validate_url,
)
from catalogue.media import check_link


class Response(io.BytesIO):
    def __init__(self, body, status=200, **headers):
        super().__init__(body)
        self.status = status
        self.headers = headers


def test_interrupted_transfer_is_retained_then_resumed_with_validator(tmp_path):
    target = tmp_path / "file.data"
    client = Mock()
    client.open.return_value = Response(b"first", **{"Content-Length": "10", "ETag": '"v1"'})
    with pytest.raises(DownloadError, match="Incomplete"):
        download(client, "https://example.org/file", target, max_bytes=100)
    assert not target.exists()
    client.open.return_value = Response(
        b"last!",
        status=206,
        **{
            "Content-Range": "bytes 5-9/10",
            "Content-Length": "5",
            "ETag": '"v1"',
        },
    )
    receipt = download(client, "https://example.org/file", target, max_bytes=100)
    assert target.read_bytes() == b"firstlast!"
    assert receipt["sha256"] == file_sha256(target)
    assert client.open.call_args.kwargs["headers"] == {"Range": "bytes=5-", "If-Range": '"v1"'}


def test_server_ignoring_range_restarts_instead_of_appending(tmp_path):
    target = tmp_path / "file.data"
    target.with_name("file.data.part").write_bytes(b"old")
    target.with_name("file.data.part.json").write_text(
        json.dumps({"url": "https://example.org/file", "etag": '"old"'})
    )
    client = Mock()
    client.open.return_value = Response(
        b"new complete", **{"Content-Length": "12", "ETag": '"new"'}
    )
    download(client, "https://example.org/file", target, max_bytes=100)
    assert target.read_bytes() == b"new complete"


@pytest.mark.parametrize("kind", ["html", "too_large", "checksum", "bad_range"])
def test_invalid_downloads_never_become_completed_files(tmp_path, kind):
    target = tmp_path / "file.data"
    client = Mock()
    body, headers, status, expected = b"body", {"Content-Length": "4"}, 200, None
    if kind == "html":
        body = b"<html>Access denied</html>"
        headers = {"Content-Type": "text/html"}
    elif kind == "too_large":
        headers = {"Content-Length": "1000"}
    elif kind == "checksum":
        expected = "0" * 64
    else:
        status = 206
        headers = {"Content-Range": "bytes 8-9/10"}
    client.open.return_value = Response(body, status=status, **headers)
    with pytest.raises(DownloadError):
        download(
            client, "https://example.org/file", target, max_bytes=100, expected_sha256=expected
        )
    assert not target.exists()


def test_existing_verified_checksum_is_reused_without_network(tmp_path):
    path = tmp_path / "file.data"
    path.write_bytes(b"content")
    client = Mock()
    receipt = download(
        client, "https://example.org/file", path, max_bytes=100, expected_sha256=file_sha256(path)
    )
    assert receipt["reused"]
    client.open.assert_not_called()


def test_private_addresses_and_unknown_hosts_are_blocked():
    with patch(
        "catalogue.http.socket.getaddrinfo", return_value=[(2, 1, 6, "", ("127.0.0.1", 443))]
    ):
        with pytest.raises(AccessBlocked):
            validate_url("https://example.org/file", {"example.org"})
    with pytest.raises(AccessBlocked):
        validate_url("https://unknown.org/file", {"example.org"})
    with pytest.raises(AccessBlocked):
        validate_url("file:///private", {"example.org"})


def test_robots_disallow_prevents_the_target_request():
    client = PublicClient({"example.org"})
    with patch("catalogue.http.validate_url") as validate, patch.object(client, "_open") as request:
        validate.return_value.scheme = "https"
        validate.return_value.netloc = "example.org"
        request.return_value = Response(b"User-agent: *\nDisallow: /\n")
        with pytest.raises(AccessBlocked, match="robots"):
            client.open("https://example.org/file")
        assert request.call_count == 1


def test_retry_after_persists_and_blocks_another_client_before_network(tmp_path):
    state = tmp_path / "cooldowns.json"
    client = PublicClient({"example.org"}, state_path=state)
    client.opener = Mock()
    client.opener.open.side_effect = urllib.error.HTTPError(
        "https://example.org/file", 429, "limited", {"Retry-After": "120"}, None
    )
    with patch("catalogue.http.validate_url"), patch.object(client, "_wait"):
        with pytest.raises(urllib.error.HTTPError):
            client._open("https://example.org/file")
    other = PublicClient({"example.org"}, state_path=state)
    other.opener = Mock()
    with patch("catalogue.http.validate_url"):
        with pytest.raises(AccessBlocked, match="cooldown"):
            other._open("https://example.org/file")
    other.opener.open.assert_not_called()


@pytest.mark.parametrize(
    "code,expected", [(404, "broken"), (410, "broken"), (403, "restricted"), (429, "rate_limited")]
)
def test_link_status_does_not_confuse_access_restrictions_with_broken_urls(code, expected):
    asset, client = Mock(), Mock()
    asset.source_url = "https://example.org/file.mp4"
    client.open.side_effect = urllib.error.HTTPError(asset.source_url, code, "test", {}, None)
    assert check_link(asset, client) == expected
    assert asset.http_status == code
    client.open.assert_called_once_with(asset.source_url, method="HEAD")


def test_successful_head_check_never_reads_a_media_body():
    class HeaderOnly(Response):
        def read(self, *args):
            raise AssertionError("A HEAD link audit must not read media data")

    asset, client = Mock(), Mock()
    asset.source_url = "https://example.org/file.mp4"
    client.open.return_value = HeaderOnly(b"", **{"Content-Type": "video/mp4"})
    assert check_link(asset, client) == "accessible"
