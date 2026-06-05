from movie2gif.updater import parse_manifest, is_newer, version_tuple


def test_parse_manifest_flat_yaml():
    text = (
        "version: 0.2.0\n"
        "exe: movie2gif.exe\n"
        "zip: movie2gif.zip\n"
        "size: 50461113\n"
        "sha512: abc123\n"
        "releaseDate: '2026-06-05T18:48:39'\n"
    )
    m = parse_manifest(text)
    assert m["version"] == "0.2.0"
    assert m["zip"] == "movie2gif.zip"
    assert m["size"] == "50461113"
    assert m["releaseDate"] == "2026-06-05T18:48:39"  # quotes stripped


def test_parse_manifest_ignores_blank_and_comments():
    text = "# release\n\nversion: 1.0.0\n  \n"
    assert parse_manifest(text)["version"] == "1.0.0"


def test_version_tuple():
    assert version_tuple("0.1.0") == (0, 1, 0)
    assert version_tuple("1.2") == (1, 2)
    assert version_tuple(" 2.0.3 ") == (2, 0, 3)


def test_is_newer_basic():
    assert is_newer("0.2.0", "0.1.0") is True
    assert is_newer("0.1.0", "0.1.0") is False
    assert is_newer("0.1.0", "0.2.0") is False


def test_is_newer_handles_uneven_length():
    # "0.1" and "0.1.0" are the SAME version, not newer either way.
    assert is_newer("0.1", "0.1.0") is False
    assert is_newer("0.1.0", "0.1") is False
    # but a real bump still wins regardless of segment count
    assert is_newer("1", "0.9.9") is True


def test_is_newer_nonnumeric_safe():
    # garbage segments degrade to 0 rather than raising
    assert is_newer("0.1.x", "0.1.0") is False


def test_update_checker_emits_available(qtbot, tmp_path):
    # Drives the real daemon-thread + queued-signal path against a local manifest.
    from movie2gif.updater import UpdateChecker

    yml = tmp_path / "latest.yml"
    yml.write_text("version: 9.9.9\nzip: movie2gif.zip\n", encoding="utf-8")
    chk = UpdateChecker("0.1.0", manifest_url=yml.as_uri(), download_url="https://x/movie2gif.zip")
    with qtbot.waitSignal(chk.updateAvailable, timeout=3000) as blocker:
        chk.start()
    assert blocker.args == ["9.9.9", "https://x/movie2gif.zip"]


def test_update_checker_up_to_date(qtbot, tmp_path):
    from movie2gif.updater import UpdateChecker

    yml = tmp_path / "latest.yml"
    yml.write_text("version: 0.1.0\n", encoding="utf-8")
    chk = UpdateChecker("0.1.0", manifest_url=yml.as_uri())
    with qtbot.waitSignal(chk.upToDate, timeout=3000):
        chk.start()


def test_update_checker_failed_on_bad_url(qtbot):
    from movie2gif.updater import UpdateChecker

    chk = UpdateChecker("0.1.0", manifest_url="file:///no/such/manifest-xyz.yml")
    with qtbot.waitSignal(chk.failed, timeout=3000):
        chk.start()
