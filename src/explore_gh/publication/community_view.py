"""Page models of the community lists (HN, Lobsters, forums), each with an AI section.

All store the same format; they differ in the names below. In the weekly forums list each
story names its origin, and so its points and discussion.
"""

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import date
from html import escape
from pathlib import Path
from urllib.parse import quote, urlsplit

from explore_gh.publication.german import (
    load_edition_files,
    long_date,
    number,
    shown_license,
)
from explore_gh.publication.withdrawals import url_key


@dataclass(frozen=True)
class Platform:
    slug: str  # first part of every address: hn/, lobsters/, forums/
    name: str
    points_key: str  # what the stored story calls its points
    discussion_pattern: str  # if the story does not name its discussion page
    place: str = ""  # "auf HN"; empty: "auf" and the name
    weekly: bool = False

    @property
    def where(self) -> str:
        return self.place or f"auf {self.name}"

    def discussion_url(self, story: dict) -> str:
        return _web_url(story.get("discussion_url")) or self.discussion_pattern.format(
            id=quote(story["id"])
        )


HN = Platform("hn", "HN", "points", "https://news.ycombinator.com/item?id={id}")
LOBSTERS = Platform("lobsters", "Lobsters", "score", "https://lobste.rs/s/{id}")
FORUMS = Platform("forums", "Foren", "points", "{id}", place="in den Foren", weekly=True)
PLATFORMS = (HN, LOBSTERS, FORUMS)

# section: (key in the stored edition, start of the heading, what the stats count: one, more)
SECTIONS = {
    "main": ("projects", "Trending", ("Open-Source-Projekt", "Open-Source-Projekte")),
    "ai": ("ai_projects", "AI-Projekte", ("AI-Projekt", "AI-Projekte")),
}


@dataclass(frozen=True)
class CommunityEntryView:
    rank: int
    owner: str  # "alice/", outside GitHub with the forge: "codeberg.org/alice/"
    name: str  # the repo: the entry's title, as in the GitHub list
    title: str  # of the story; it names the discussion, not the entry
    repository_url: str | None  # None: withdrawn, shown without a link
    project_url: str | None
    discussion_url: str
    description: str
    language: str | None
    license_id: str | None
    points: str
    points_label: str  # "HN-Punkte", "Punkte auf Lobsters"
    discussion_label: str  # "Diskussion auf HN: <title of the story>"
    comments: str
    reasons: list[str]  # "Warum Platz …?", empty for editions before 2026-11-13
    # (label, address) of the other discussions of the repo, empty before 2026-11-23
    other_discussions: list[tuple[str, str]]
    withdrawn: str | None = None  # the note of a withdrawn repo


@dataclass(frozen=True)
class CommunityEditionView:
    """One section of one day, ready for the page."""

    day: date
    section: str  # "main" or "ai"
    heading: str  # "Trending auf HN"
    title: str  # heading plus date
    url: str
    stats: str
    points_label: str
    discussion_label: str
    empty_text: str
    entries: list[CommunityEntryView]


@dataclass(frozen=True)
class CommunityDay:
    day: date
    main: CommunityEditionView
    ai: CommunityEditionView

    def section(self, name: str) -> CommunityEditionView:
        return self.main if name == "main" else self.ai


def section_url(platform: Platform, section: str) -> str:
    """Address of the newest edition of a section: hn/ or hn/ai/."""
    return f"{platform.slug}/" if section == "main" else f"{platform.slug}/ai/"


def section_heading(platform: Platform, section: str) -> str:
    return f"{SECTIONS[section][1]} {platform.where}"


def load_community_editions(
    directory: Path, platform: Platform, withdrawn: Mapping[str, str] = {}
) -> list[CommunityDay]:
    """All days of a platform, oldest first. `withdrawn` maps addresses to notes."""
    days = []
    for data in load_edition_files(directory, f"{platform.name}-Ausgabe"):
        day = date.fromisoformat(data["day"])
        days.append(
            CommunityDay(
                day=day,
                main=_edition_view(platform, "main", day, data, withdrawn),
                ai=_edition_view(platform, "ai", day, data, withdrawn),
            )
        )
    return days


def community_feed_html(view: CommunityEditionView) -> str:
    if not view.entries:
        return f"<p>{view.empty_text}.</p>"
    items = "".join(
        f"<li>{escape(entry.owner + entry.name)} ({escape(entry.withdrawn)})</li>"
        if entry.withdrawn
        else f'<li><a href="{escape(entry.repository_url)}">{escape(entry.owner + entry.name)}</a>'
        f" ({entry.points} {escape(entry.points_label)}, {entry.comments} Kommentare)"
        f' · <a href="{escape(entry.discussion_url)}">{escape(entry.discussion_label)}</a>'
        + "".join(
            f' · <a href="{escape(url)}">{escape(label)}</a>'
            for label, url in entry.other_discussions
        )
        + "</li>"
        for entry in view.entries
    )
    return f"<ol>{items}</ol>"


def _edition_view(
    platform: Platform, section: str, day: date, data: dict, withdrawn: Mapping[str, str]
) -> CommunityEditionView:
    key, _, (one, more) = SECTIONS[section]
    projects = data.get(key, [])  # editions before 2026-11-13 have no AI section
    heading = section_heading(platform, section)
    return CommunityEditionView(
        day=day,
        section=section,
        heading=heading,
        title=f"{heading}, Woche vom {long_date(day)}"
        if platform.weekly
        else f"{heading} vom {long_date(day)}",
        url=f"{section_url(platform, section)}{day:%Y/%m/%d}/",
        stats=f"{len(projects)} {one if len(projects) == 1 else more}",
        points_label=f"{platform.name}-Punkte",
        discussion_label=f"Diskussion auf {platform.name}",
        empty_text="Diese Woche nichts gefunden" if platform.weekly else "Heute nichts gefunden",
        entries=[
            _entry_view(platform, project, rank, withdrawn.get(url_key(project["repository_url"])))
            for rank, project in enumerate(projects, 1)
        ],
    )


def _entry_view(
    platform: Platform, project: dict, rank: int, withdrawn: str | None
) -> CommunityEntryView:
    story = project["story"]
    origin = story.get("origin")
    if origin:
        points_label = f"{origin['points_label']} auf {origin['name']}"
    else:
        points_label = f"{platform.name}-Punkte"
    other_discussions = []
    for other in project.get("other_stories", []):
        url = _web_url(platform.discussion_url(other))  # a forums story names its own
        if url:
            other_discussions.append((_discussion_label(platform, other), url))
    owner, name = _owner_and_name(project["repository_url"])
    return CommunityEntryView(
        rank=rank,
        owner=owner,
        name=name,
        title=story["title"],
        repository_url=None if withdrawn else _web_url(project["repository_url"]),
        project_url=None if withdrawn else _web_url(project["project_url"]),
        discussion_url=platform.discussion_url(story),
        description=project["description"],
        language=project["language"],
        license_id=shown_license(project["license_id"]),
        points=number(story[platform.points_key]),
        points_label=points_label,
        discussion_label=_discussion_label(platform, story),
        comments=number(story["comments"]),
        reasons=list(project.get("reasons", [])),
        other_discussions=other_discussions,
        withdrawn=withdrawn,
    )


def _discussion_label(platform: Platform, story: dict) -> str:
    origin = story.get("origin")
    return f"Diskussion auf {origin['name'] if origin else platform.name}: {story['title']}"


def _owner_and_name(repository_url: str) -> tuple[str, str]:
    """ "alice/" and "tiny-editor"; outside GitHub the forge comes first."""
    parsed = urlsplit(repository_url)
    *path, name = [part for part in parsed.path.split("/") if part] or [""]
    host = (parsed.hostname or "").removeprefix("www.")
    owner = "".join(f"{part}/" for part in path)
    return (owner if host == "github.com" else f"{host}/{owner}"), name


def _web_url(value) -> str | None:
    if not isinstance(value, str):
        return None
    parsed = urlsplit(value)
    return value if parsed.scheme in {"http", "https"} and parsed.hostname else None
