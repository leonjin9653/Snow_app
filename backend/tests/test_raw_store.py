from datetime import datetime, timedelta, timezone

from collectors.raw_store import save_raw


def test_writes_file_and_returns_relative_path(tmp_path):
    fetched_at = datetime(2026, 12, 21, 15, 30, 5, tzinfo=timezone.utc)
    path = save_raw("moonstone", fetched_at, "<html>hi</html>", base_dir=tmp_path)

    assert path == "moonstone/2026/12/20261221T153005Z.html"
    assert (tmp_path / path).read_text(encoding="utf-8") == "<html>hi</html>"


def test_filename_is_in_utc(tmp_path):
    toronto = timezone(timedelta(hours=-5))
    fetched_at = datetime(2026, 12, 31, 22, 0, 0, tzinfo=toronto)  # = Jan 1, 03:00 UTC
    path = save_raw("moonstone", fetched_at, "x", extension="json", base_dir=tmp_path)

    assert path == "moonstone/2027/01/20270101T030000Z.json"
