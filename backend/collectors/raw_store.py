"""Save raw scraped pages to disk so parsers can be fixed and old pages re-parsed later."""

from datetime import datetime, timezone
from pathlib import Path

# backend/raw_payloads/ (ignored by git)
RAW_DIR = Path(__file__).resolve().parent.parent / "raw_payloads"


def save_raw(slug: str, fetched_at: datetime, content: str, extension: str = "html",
             base_dir: Path = RAW_DIR) -> str:
    """Write one raw payload and return its path relative to base_dir.

    Layout: <slug>/<YYYY>/<MM>/<YYYYMMDDTHHMMSSZ>.<extension>
    The returned relative path is what goes in scrape_runs.raw_payload_path,
    so the files can later move to other storage without rewriting the rows.
    """
    stamp = fetched_at.astimezone(timezone.utc)
    relative = Path(slug) / f"{stamp:%Y}" / f"{stamp:%m}" / f"{stamp:%Y%m%dT%H%M%SZ}.{extension}"
    full_path = base_dir / relative
    full_path.parent.mkdir(parents=True, exist_ok=True)
    full_path.write_text(content, encoding="utf-8")
    return relative.as_posix()
