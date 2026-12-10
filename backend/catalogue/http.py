"""Polite public HTTP transport and validator-bound resumable downloads."""

import hashlib
import ipaddress
import json
import re
import socket
import time
import urllib.error
import urllib.parse
import urllib.request
import urllib.robotparser
from datetime import UTC, datetime
from email.utils import parsedate_to_datetime
from pathlib import Path

USER_AGENT = "BSLLectureTranslatorDatasetAudit/0.2"
METADATA_URL = "https://www.robots.ox.ac.uk/~vgg/research/bsldict/data/bsldict_v1.pkl"


class DownloadError(ValueError):
    pass


class AccessBlocked(DownloadError):
    pass


def validate_url(url, allowed_hosts):
    parsed = urllib.parse.urlsplit(url)
    if (
        parsed.scheme not in {"http", "https"}
        or parsed.username
        or parsed.password
        or parsed.fragment
        or parsed.hostname not in allowed_hosts
        or parsed.port not in {None, 80, 443}
    ):
        raise AccessBlocked("URL is outside the explicitly allowed public hosts")
    addresses = socket.getaddrinfo(parsed.hostname, parsed.port or 443, type=socket.SOCK_STREAM)
    if not addresses or any(not ipaddress.ip_address(item[4][0]).is_global for item in addresses):
        raise AccessBlocked("Private or non-public network addresses are forbidden")
    return parsed


class SafeRedirect(urllib.request.HTTPRedirectHandler):
    def __init__(self, allowed_hosts):
        self.allowed_hosts = allowed_hosts
        self.before_redirect = None

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        validate_url(newurl, self.allowed_hosts)
        if urllib.parse.urlsplit(req.full_url).scheme == "https" and newurl.startswith("http:"):
            raise AccessBlocked("HTTPS downgrade redirect refused")
        if self.before_redirect and not urllib.parse.urlsplit(req.full_url).path.endswith(
            "/robots.txt"
        ):
            self.before_redirect(newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


class PublicClient:
    def __init__(self, allowed_hosts, interval=2.0, state_path=None):
        self.allowed_hosts = set(allowed_hosts)
        self.interval = max(2.0, interval)
        self.last_request = 0.0
        self.robots = {}
        self.state_path = Path(state_path) if state_path else None
        self.cooldowns = (
            json.loads(self.state_path.read_text())
            if self.state_path and self.state_path.exists()
            else {}
        )
        redirects = SafeRedirect(self.allowed_hosts)
        redirects.before_redirect = self._redirect_access
        self.opener = urllib.request.build_opener(redirects)

    def _redirect_access(self, url):
        self._guard_cooldown(url)
        self.ensure_access(url)
        self._wait()

    def _wait(self):
        time.sleep(max(0, self.interval - (time.monotonic() - self.last_request)))
        self.last_request = time.monotonic()

    def _open(self, url, method="GET", headers=None):
        validate_url(url, self.allowed_hosts)
        self._guard_cooldown(url)
        self._wait()
        request = urllib.request.Request(
            url,
            method=method,
            headers={
                "User-Agent": USER_AGENT,
                "Accept-Encoding": "identity",
                **(headers or {}),
            },
        )
        try:
            return self.opener.open(request, timeout=30)
        except urllib.error.HTTPError as exc:
            if exc.code == 429:
                value = exc.headers.get("Retry-After", "60")
                try:
                    delay = max(1, int(value))
                except ValueError:
                    try:
                        date = parsedate_to_datetime(value)
                        delay = max(
                            1,
                            (
                                date.replace(tzinfo=date.tzinfo or UTC) - datetime.now(UTC)
                            ).total_seconds(),
                        )
                    except (ValueError, TypeError):
                        delay = 60
                self.cooldowns[urllib.parse.urlsplit(url).hostname] = time.time() + delay
                if self.state_path:
                    self.state_path.parent.mkdir(parents=True, exist_ok=True)
                    temporary = self.state_path.with_suffix(".tmp")
                    temporary.write_text(json.dumps(self.cooldowns), encoding="utf-8")
                    temporary.replace(self.state_path)
            raise

    def _guard_cooldown(self, url):
        until = self.cooldowns.get(urllib.parse.urlsplit(url).hostname, 0)
        if until > time.time():
            raise AccessBlocked("Host Retry-After cooldown is still active; no request sent")

    def ensure_access(self, url):
        parsed = validate_url(url, self.allowed_hosts)
        origin = f"{parsed.scheme}://{parsed.netloc}"
        if origin not in self.robots:
            parser = urllib.robotparser.RobotFileParser(origin + "/robots.txt")
            try:
                with self._open(origin + "/robots.txt") as response:
                    body = response.read(256 * 1024).decode("utf-8", errors="replace")
                parser.parse(body.splitlines())
            except urllib.error.HTTPError as exc:
                if exc.code in {404, 410}:
                    parser.parse([])
                else:
                    raise AccessBlocked(
                        f"Robots policy unavailable or restricted (HTTP {exc.code})"
                    ) from exc
            self.robots[origin] = parser
        parser = self.robots[origin]
        if not parser.can_fetch(USER_AGENT, url):
            raise AccessBlocked("robots.txt disallows this URL")
        self.interval = max(self.interval, parser.crawl_delay(USER_AGENT) or 0)
        rate = parser.request_rate(USER_AGENT)
        if rate and rate.requests:
            self.interval = max(self.interval, rate.seconds / rate.requests)

    def open(self, url, method="GET", headers=None):
        self.ensure_access(url)
        return self._open(url, method, headers)


class PublishedMetadataClient(PublicClient):
    """One user-requested file explicitly published for wget download, not a crawler.

    Oxford's robots.txt restricts general crawling. This class is limited to the exact
    metadata URL in its download script and CC BY dataset documentation. All media/link
    crawling uses PublicClient and its robots rules; there is no general bypass switch.
    """

    def __init__(self, state_path=None):
        super().__init__({"www.robots.ox.ac.uk"}, state_path=state_path)

    def open(self, url, method="GET", headers=None):
        if url != METADATA_URL:
            raise AccessBlocked("Only the publisher's explicit metadata download is authorised")
        return self._open(url, method, headers)


def file_sha256(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def download(client, url, target, *, max_bytes, expected_sha256=None):
    """Only rename a complete, length-checked body; resume using ETag/Last-Modified.

    Interrupted transfers retain .part and .part.json. Invalid ranges never append.
    HTTP 429 is returned to the operator; no automatic retry or access restriction bypass.
    """
    target = Path(target)
    target.parent.mkdir(parents=True, exist_ok=True)
    partial = target.with_name(target.name + ".part")
    state_path = target.with_name(target.name + ".part.json")
    if any(item.is_symlink() for item in (target, partial, state_path)):
        raise DownloadError("Symlink download destinations are forbidden")
    state = json.loads(state_path.read_text()) if state_path.exists() else {}
    if target.exists():
        digest = file_sha256(target)
        if expected_sha256 and digest == expected_sha256:
            return {"bytes": target.stat().st_size, "sha256": digest, "reused": True}
        raise DownloadError("Existing file needs an expected checksum before it can be reused")
    headers = {}
    offset = partial.stat().st_size if partial.exists() else 0
    validator = state.get("etag") or state.get("last_modified")
    if offset and state.get("url") == url and validator:
        headers = {"Range": f"bytes={offset}-", "If-Range": validator}
    else:
        offset = 0
    with client.open(url, headers=headers) as response:
        content_type = response.headers.get("Content-Type", "").lower()
        if "text/html" in content_type:
            raise DownloadError("HTML is not a dataset or media file")
        if response.status == 206:
            match = re.fullmatch(
                r"bytes (\d+)-(\d+)/(\d+)", response.headers.get("Content-Range", "")
            )
            if not match or int(match[1]) != offset or not headers:
                raise DownloadError("Server returned an inconsistent resume range")
            total = int(match[3])
            if validator != (response.headers.get("ETag") or response.headers.get("Last-Modified")):
                raise DownloadError("Resume validator changed")
        elif response.status == 200:
            offset = 0
            total = (
                int(response.headers["Content-Length"])
                if response.headers.get("Content-Length")
                else None
            )
        else:
            raise DownloadError(f"Unexpected download status {response.status}")
        if total is not None and total > max_bytes:
            raise DownloadError("File exceeds the configured size limit")
        state = {
            "url": url,
            "etag": response.headers.get("ETag"),
            "last_modified": response.headers.get("Last-Modified"),
            "total": total,
        }
        state_path.write_text(json.dumps(state), encoding="utf-8")
        with partial.open("ab" if offset else "wb") as output:
            while chunk := response.read(1024 * 1024):
                output.write(chunk)
                if output.tell() > max_bytes:
                    raise DownloadError("File exceeds the configured size limit")
    if total is not None and partial.stat().st_size != total:
        raise DownloadError("Incomplete transfer retained for resume")
    if partial.stat().st_size == 0:
        raise DownloadError("Empty file")
    with partial.open("rb") as stream:
        prefix = stream.read(64).lstrip().lower()
    if prefix.startswith((b"<!doctype", b"<html")):
        raise DownloadError("HTML body masquerading as a file")
    digest = file_sha256(partial)
    if expected_sha256 and digest != expected_sha256:
        raise DownloadError("Checksum mismatch; file not promoted")
    partial.replace(target)
    state_path.unlink(missing_ok=True)
    return {
        "bytes": target.stat().st_size,
        "sha256": digest,
        "reused": False,
        "etag": state["etag"],
        "last_modified": state["last_modified"],
    }
