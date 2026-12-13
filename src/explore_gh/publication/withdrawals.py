"""The withdrawn repos as the pages need them: the set of their addresses.

Reads data/withdrawn.json, the same file the collection uses. A withdrawn repo leaves the
pages and feeds without a word. See docs/ausgabe.md, "Zurückziehen".
"""

import json
from pathlib import Path

FORMAT_VERSION = 1


def load_withdrawn(path: Path | str | None) -> frozenset[str]:
    """The addresses of the withdrawn repos, as url_key gives them. No file: none."""
    if path is None or not Path(path).exists():
        return frozenset()
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if data.get("format_version") != FORMAT_VERSION:
        raise ValueError(f"{Path(path).name}: unbekannte format_version")
    return frozenset(url_key(item["repository_url"]) for item in data["withdrawals"])


def url_key(url: str) -> str:
    return url.rstrip("/").casefold()
