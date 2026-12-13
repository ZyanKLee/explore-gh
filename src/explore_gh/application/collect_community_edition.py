"""Finds the stories of a platform, resolves their projects and stores the edition.

The same use case for the daily HN list and the weekly forums list. See docs/community.md.
"""

import logging
from collections.abc import Mapping, Sequence
from datetime import timedelta

from explore_gh.application.ports import (
    AlreadyPublished,
    Clock,
    CommunityEditionStore,
    CommunityReviewer,
    ProjectResolver,
    SourceUnavailable,
    StorySource,
)
from explore_gh.application.publish_edition import MAX_REVIEW_ROUNDS
from explore_gh.domain.community import (
    CommunityCurator,
    CommunityEdition,
    Platform,
    edition_day,
)
from explore_gh.domain.curation import COOLDOWN_DAYS
from explore_gh.domain.review import REVIEWER_NAME, Review
from explore_gh.domain.withdrawal import Withdrawal

log = logging.getLogger(__name__)


class CollectCommunityEdition:
    def __init__(
        self,
        platform: Platform,
        story_source: StorySource,
        resolver: ProjectResolver,
        edition_store: CommunityEditionStore,
        clock: Clock,
        limit: int | None = None,
        withdrawals: Sequence[Withdrawal] = (),
        reviewer: CommunityReviewer | None = None,
        max_review_rounds: int = MAX_REVIEW_ROUNDS,
    ):
        self._platform = platform
        self._stories = story_source
        self._resolver = resolver
        self._editions = edition_store
        self._clock = clock
        self._limit = limit
        self._withdrawals = withdrawals
        self._reviewer = reviewer
        self._max_review_rounds = max_review_rounds

    def run(self) -> CommunityEdition:
        """The edition of today, or of this week's Monday for a weekly list.

        If there is one already, nothing is fetched. A weekly run that failed on Monday is
        made up for on the following days.
        """
        now = self._clock.now()
        today = edition_day(self._platform, now.date())
        name = self._platform.name
        if existing := self._editions.load(today):
            log.info("%s-Ausgabe vom %s gibt es schon, nichts zu tun", name, today)
            return existing

        stories = self._stories.discover(now, self._limit)
        candidates = []
        for story in stories:
            try:
                project = self._resolver.resolve(story)
            except SourceUnavailable as error:
                log.warning("%s-Story ohne Projekt (%s): %s", name, story.url, error)
                continue
            if project is not None:
                candidates.append(project)

        past = self._editions.since(today - timedelta(days=COOLDOWN_DAYS))
        reviews: dict[str, Review] = {}
        read_only: set[str] | None = None
        if self._reviewer:
            reviews, read_only = self._review(today, candidates, past)
        shown_from = [c for c in candidates if read_only is None or c.key in read_only]
        edition = self._curate(today, shown_from, past, reviews)
        try:
            self._editions.save(edition)
        except AlreadyPublished:
            # another run was faster
            if existing := self._editions.load(today):
                return existing
            raise
        log.info(
            "%s-Ausgabe: %d Storys, %d Projekte, %d AI-Projekte",
            name, len(stories), len(edition.main), len(edition.ai),
        )  # fmt: skip
        return edition

    def _curate(self, day, candidates, past, reviews: Mapping[str, Review]) -> CommunityEdition:
        return CommunityCurator().curate(
            self._platform, day, candidates, past, self._withdrawals, reviews
        )

    def _review(self, day, candidates, past) -> tuple[dict[str, Review], set[str] | None]:
        """Lets the reviewer read the projects that would be shown, and only those.

        A project it takes out makes room for the next one, read in the next round. Without
        an answer the edition appears without review: better than no edition. If the rounds
        run out, the second value names the projects read: only they may appear.
        """
        asked: set[str] = set()
        found: dict[str, Review] = {}
        read_only: set[str] | None = None
        for _ in range(self._max_review_rounds):
            edition = self._curate(day, candidates, past, found)
            pending = [p for p in edition.main + edition.ai if p.key not in asked]
            if not pending:
                break
            asked |= {p.key for p in pending}
            try:
                reviews = self._reviewer.review_projects(pending)
            except SourceUnavailable as error:
                log.warning("Gegenlesen ausgefallen, die Ausgabe erscheint ohne: %s", error)
                break
            found |= reviews
            # the model's reasons stay in the log of the run, never in the data
            for project in pending:
                review = reviews.get(project.key)
                if review and review.excludes:
                    log.info(
                        "%s: %s herausgenommen (%s): %s",
                        REVIEWER_NAME, project.repository_url, review.category, review.reason,
                    )  # fmt: skip
                elif review and review.ai_focus and project in edition.main:
                    log.info(
                        "%s: %s in die AI-Sektion verschoben: %s",
                        REVIEWER_NAME, project.repository_url, review.reason,
                    )  # fmt: skip
        else:  # the rounds ran out: what moved up last was never read
            edition = self._curate(day, candidates, past, found)
            if unread := [
                p.repository_url for p in edition.main + edition.ai if p.key not in asked
            ]:
                read_only = asked
                log.warning(
                    "Gegenlesen: Runden aufgebraucht, %d Projekte nicht gelesen und weggelassen: %s",
                    len(unread), ", ".join(unread),
                )  # fmt: skip
        if found:
            log.info("%s-Gegenlesen: %d gelesen", self._platform.name, len(found))
        return found, read_only
