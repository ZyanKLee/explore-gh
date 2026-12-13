from datetime import date, timedelta

import pytest
from builders import NOW, TODAY, make_project, make_story

from explore_gh.domain.community import (
    HN,
    LOBSTERS,
    CommunityCurator,
    CommunityEdition,
    is_open_source_license,
    repository_key,
)
from explore_gh.domain.review import Review
from explore_gh.domain.withdrawal import Withdrawal

curator = CommunityCurator()


def curate(*candidates, past=(), withdrawals=(), reviews=None):
    return curator.curate(HN, TODAY, candidates, past, withdrawals, reviews or {})


def urls(projects):
    return [project.repository_url for project in projects]


def project(name, points=100, comments=10, **overrides):
    overrides.setdefault("description", f"A tool called {name}")
    return make_project(
        f"https://github.com/{name}",
        story=make_story(name, points=points, comments=comments),
        **overrides,
    )


def test_the_platform_points_decide_the_rank():
    edition = curate(project("a/low", points=60, language="Go"), project("b/high", points=300))

    assert urls(edition.main) == ["https://github.com/b/high", "https://github.com/a/low"]


def test_on_a_tie_comments_then_the_newer_story_win():
    older = make_story("1", points=100, comments=5, created_at=NOW - timedelta(hours=9))
    newer = make_story("2", points=100, comments=5, created_at=NOW - timedelta(hours=1))
    edition = curate(
        project("a/x", points=100, comments=5, language="Go"),
        project("b/x", points=100, comments=50, language="C"),
        make_project("https://github.com/c/old", story=older, language="Zig"),
        make_project("https://github.com/d/new", story=newer, language="Lua"),
    )

    assert urls(edition.main)[0] == "https://github.com/b/x"
    assert urls(edition.main).index("https://github.com/d/new") < urls(edition.main).index(
        "https://github.com/c/old"
    )


@pytest.mark.parametrize(
    "overrides",
    [
        {"license_id": None},
        {"license_id": "BUSL-1.1"},
        {"has_code": False},
        {"is_fork": True},
        {"is_archived": True},
        {"description": "A curated list of editors"},
        {"readme": ""},
        {"description": "A Bitcoin wallet"},
    ],
)
def test_only_open_source_projects_with_code_and_without_github_exclusions_stay(overrides):
    assert curate(project("a/x", **overrides)).main == ()


def test_an_unreadable_readme_is_no_reason_to_exclude():
    assert len(curate(project("a/x", readme=None)).main) == 1


def test_an_unrecognized_license_file_counts_as_open_source_and_says_so():
    (chosen,) = curate(project("a/x", license_id="NOASSERTION")).main

    assert (
        "Lizenzdatei vorhanden, die die Forge nicht erkennt. Zählt als Open Source."
        in chosen.reasons
    )


def test_a_repo_linked_by_two_stories_counts_once_with_the_better_story():
    edition = curate(
        project("a/x", points=80),
        make_project("https://github.com/A/X/", story=make_story("9", points=300)),
    )

    assert len(edition.main) == 1
    assert edition.main[0].story.points == 300


def test_ai_projects_go_to_the_ai_section():
    edition = curate(
        project("a/llm-chat", description="A chatbot"), project("b/editor", language="Go")
    )

    assert urls(edition.ai) == ["https://github.com/a/llm-chat"]
    assert urls(edition.main) == ["https://github.com/b/editor"]
    assert any(reason.startswith("Name: AI-Begriffe") for reason in edition.ai[0].reasons)


def test_repos_of_the_own_editions_of_the_last_30_days_are_blocked():
    shown = CommunityEdition(HN, TODAY - timedelta(days=29), main=(project("a/x"),))
    expired = CommunityEdition(HN, TODAY - timedelta(days=30), ai=(project("b/y", language="Go"),))

    edition = curate(project("A/X"), project("b/y", language="Go"), past=[shown, expired])

    assert urls(edition.main) == ["https://github.com/b/y"]


def test_the_variety_rule_counts_owners_per_forge():
    edition = curate(
        project("alice/a", language="Go"),
        project("alice/b", language="C"),
        project("alice/c", language="Zig"),
        make_project("https://codeberg.org/alice/d", story=make_story("d"), language="Lua"),
    )

    assert len(edition.main) == 3


def test_the_reason_says_how_the_repo_was_found():
    direct = curate(project("a/x")).main[0]
    via_site = curate(
        make_project(
            "https://github.com/rust-lang/rust",
            project_url="https://blog.rust-lang.org/2026/11/12/x",
            linked_directly=False,
        )
    ).main[0]

    assert direct.reasons[0] == "Die Story verlinkt das Repo direkt."
    assert via_site.reasons[0] == (
        "Gefunden über einen Link auf blog.rust-lang.org. Repo und Story teilen „lang“, „rust“, „rustlang“."
    )


class TestCommunityEdition:
    def test_refuses_a_repo_twice(self):
        with pytest.raises(ValueError):
            CommunityEdition(LOBSTERS, TODAY, main=(project("a/x"),), ai=(project("A/x/"),))

    def test_refuses_three_repos_of_an_owner(self):
        with pytest.raises(ValueError):
            CommunityEdition(
                HN, TODAY, main=tuple(project(f"a/{i}", language=f"L{i}") for i in range(3))
            )


def test_repository_key_ignores_case_and_a_trailing_slash():
    assert repository_key("https://github.com/A/X/") == repository_key("https://github.com/a/x")


@pytest.mark.parametrize(
    "license_id, expected",
    [("MIT", True), ("NOASSERTION", True), ("BUSL-1.1", False), (None, False)],
)
def test_open_source_licenses(license_id, expected):
    assert is_open_source_license(license_id) is expected


def test_platforms_know_their_discussion_pages():
    assert HN.discussion_url("123") == "https://news.ycombinator.com/item?id=123"
    assert LOBSTERS.discussion_url("abc") == "https://lobste.rs/s/abc"


def test_a_withdrawn_project_is_never_chosen_again():
    withdrawal = Withdrawal("https://github.com/b/high", date(2026, 11, 21), "Raubkopie")

    edition = curate(project("a/low", points=60), project("b/high"), withdrawals=[withdrawal])

    assert urls(edition.main) == ["https://github.com/a/low"]


class TestReview:
    def test_a_project_the_review_takes_out_is_not_chosen(self):
        reviews = {repository_key("https://github.com/b/high"): Review("piracy", "Crack.")}

        edition = curate(project("a/low", points=60), project("b/high"), reviews=reviews)

        assert urls(edition.main) == ["https://github.com/a/low"]

    def test_ai_focus_moves_a_project_of_the_main_list_to_the_ai_section(self):
        reviews = {repository_key("https://github.com/a/x"): Review("ai_focus", "Ein Agent.")}

        edition = curate(project("a/x"), reviews=reviews)

        assert edition.main == ()
        (moved,) = edition.ai
        assert moved.reasons[-1] == "Gegengelesen von Copilot: AI als Thema"

    def test_a_project_read_and_kept_says_so(self):
        reviews = {repository_key("https://github.com/a/x"): Review("ok", "Ein Editor.")}

        (kept,) = curate(project("a/x"), reviews=reviews).main

        assert kept.reasons[-1] == "Gegengelesen von Copilot: unauffällig"

    def test_ai_focus_counts_as_ok_in_the_ai_section(self):
        chatbot = project("a/bot", description="A chatbot", topics=("llm", "chatbot"))
        reviews = {chatbot.key: Review("ai_focus", "Ein Chatbot.")}

        (shown,) = curate(chatbot, reviews=reviews).ai

        assert shown.reasons[-1] == "Gegengelesen von Copilot: unauffällig"

    def test_a_project_not_read_has_no_review_line(self):
        (shown,) = curate(project("a/x")).main

        assert not any(reason.startswith("Gegengelesen") for reason in shown.reasons)


def test_an_excluded_topic_keeps_a_project_out_of_the_community_lists_too():
    edition = curate(project("a/x", topics=("roblox",)), project("b/y", language="Go"))

    assert urls(edition.main) == ["https://github.com/b/y"]
