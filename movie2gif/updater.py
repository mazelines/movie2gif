"""Best-effort 'is there a newer build?' check against the web manifest.

The deploy step (scripts/deploy.py) uploads `latest.yml` next to the release
artifacts on the web host. On startup the app fetches that manifest in a daemon
thread, compares its `version:` to the running `movie2gif.__version__`, and — if
newer — emits a Qt signal so the GUI can offer a download link.

Deliberately dependency-free: the manifest is a flat `key: value` YAML we author
ourselves, so a tiny parser avoids bundling PyYAML (keeps the slim .exe small).
A failed check (offline, host down, malformed) is swallowed — it must never
disrupt the conversion workflow.
"""

from __future__ import annotations

import re
import urllib.request

from PySide6.QtCore import QObject, Signal

MANIFEST_URL = "https://mazeline.tech/updates/movie2gif/latest.yml"
DOWNLOAD_URL = "https://mazeline.tech/updates/movie2gif/movie2gif.zip"


def parse_manifest(text: str) -> dict[str, str]:
    """Parse a flat `key: value` manifest (one pair per line).

    Blank lines and `#` comments are ignored; surrounding quotes on values are
    stripped. Not a general YAML parser — only the manifest we generate.
    """
    out: dict[str, str] = {}
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or ":" not in line:
            continue
        key, value = line.split(":", 1)
        out[key.strip()] = value.strip().strip("'\"")
    return out


def version_tuple(s: str) -> tuple[int, ...]:
    """Split a dotted version into ints; non-numeric segments degrade to 0."""
    parts = re.split(r"[.\-+]", s.strip())
    return tuple(int(p) if p.isdigit() else 0 for p in parts)


def is_newer(remote: str, local: str) -> bool:
    """True if `remote` is a strictly higher version than `local`.

    Segment counts are padded so "0.1" and "0.1.0" compare equal.
    """
    r, l = version_tuple(remote), version_tuple(local)
    n = max(len(r), len(l))
    r += (0,) * (n - len(r))
    l += (0,) * (n - len(l))
    return r > l


def fetch_manifest(url: str = MANIFEST_URL, timeout: float = 5.0) -> dict[str, str]:
    """GET the manifest URL and parse it. Raises on network/HTTP errors."""
    req = urllib.request.Request(url, headers={"User-Agent": "movie2gif-updater"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:  # noqa: S310 — fixed https host
        text = resp.read().decode("utf-8", "replace")
    return parse_manifest(text)


class UpdateChecker(QObject):
    """Fires `updateAvailable(version, download_url)` if the host has a newer build.

    Runs the blocking fetch on a daemon thread so it neither blocks the GUI nor
    keeps the process alive on exit. Results arrive on the GUI thread via queued
    signal delivery. All three signals are mutually exclusive per `start()`.
    """

    updateAvailable = Signal(str, str)  # remote_version, download_url
    upToDate = Signal(str)  # current/remote version
    failed = Signal(str)  # error message (swallowed by callers in practice)

    def __init__(
        self,
        local_version: str,
        manifest_url: str = MANIFEST_URL,
        download_url: str = DOWNLOAD_URL,
    ) -> None:
        super().__init__()
        self._local = local_version
        self._manifest_url = manifest_url
        self._download_url = download_url

    def start(self) -> None:
        import threading

        threading.Thread(target=self._run, daemon=True).start()

    def _run(self) -> None:
        try:
            data = fetch_manifest(self._manifest_url)
            remote = data.get("version", "")
            if remote and is_newer(remote, self._local):
                self.updateAvailable.emit(remote, self._download_url)
            else:
                self.upToDate.emit(remote or self._local)
        except Exception as e:  # noqa: BLE001 — best-effort, never disrupt the app
            self.failed.emit(str(e))
