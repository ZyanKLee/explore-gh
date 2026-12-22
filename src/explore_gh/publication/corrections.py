"""Corrections to published editions, as the pages need them.

Editions never change. When a fact in one is plainly out of date, such as a project's
homepage that moved, the owner writes the correction by hand into data/corrections.json,
and the pages show it in place of the stored value. See docs/veroeffentlichung.md.
"""

import json
from pathlib import Path

from explore_gh.publication.withdrawals import url_key

FORMAT_VERSION = 1


def load_homepages(path: Path | str | None) -> dict[str, str]:
    """The corrected homepage of each repo, by its address as url_key gives it."""
    if path is None or not Path(path).exists():
        return {}
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if data.get("format_version") != FORMAT_VERSION:
        raise ValueError(f"{Path(path).name}: unbekannte format_version")
    return {url_key(item["repository_url"]): item["homepage"] for item in data["homepages"]}
