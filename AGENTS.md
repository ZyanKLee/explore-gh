# explore-gh

Eine persönliche Explore-Seite für Open-Source-Software. Die Hauptliste zeigt
aufstrebende, aktive GitHub-Repos, die überwiegend von Menschen geschrieben wurden.
Separate Plattformlisten (HN täglich, Foren wöchentlich) zeigen trendende OSS-Projekte von
GitHub, GitLab und öffentlichen Gitea-/Forgejo-Instanzen. Reine AI- und LLM-Tools
sollen die Hauptliste nicht verwässern.

Der Projektinhaber ist kein Software-Entwickler. Code und Workflows deshalb einfach,
gut nachvollziehbar und wartungsarm halten.

## Werkzeuge

Primäre Datenquelle ist GitHub selbst:

- **REST API (v3)**
  - `/search/repositories` für die Kandidatensuche (z. B. `stars:>N pushed:>DATUM`).
    Pro Suchanfrage höchstens 1000 Ergebnisse, etwa 30 Suchanfragen pro Minute mit
    Token. Größere Mengen über aufgeteilte Anfragen holen (nach Sprache, Zeitraum,
    Sternbereich).
  - Sternverlauf: `GET /repos/{owner}/{repo}/stargazers/history` (neue Sterne je Tag).
    Stargazer-Listen gibt GitHub seit Juli 2026 nur noch an Admins und Mitarbeiter
    eines Repos heraus, sie sind für uns nicht nutzbar.
  - Weitere Repo-Details bei Bedarf: Sprachen, Releases, Contributors,
    `/stats/commit_activity`.
  - Etwa 5000 Anfragen pro Stunde mit Token.
- **GraphQL API (v4)**: um viele Felder vieler Repos gebündelt abzufragen.
  Punktbasiertes Limit, etwa 5000 Punkte pro Stunde.

Es gibt keine offizielle Trending- oder Explore-API. Trending berechnen wir selbst.

## Zusätzliche Datenquellen (vorgemerkt)

- GH Archive (gharchive.org, auch BigQuery): alle öffentlichen Ereignisse, für eigenes Trending
- OSS Insight (ossinsight.io): Trending und Statistiken per API
- ecosyste.ms: Repos, Pakete, Abhängigkeiten, Commits
- deps.dev und OpenSSF Scorecard: Abhängigkeiten, Qualitätssignale
- Paket-Registries (crates.io, PyPI, npm …): Downloadzahlen
- Hacker News (Algolia-API), Lobste.rs, Reddit: eigene Trendlisten, keine Signale in
  der GitHub-Bewertung

Awesome-Listen bewusst **nicht** verwenden.

## Bisherige Entscheidungen

- **AI als Thema** (Tools, die ausschließlich für den Einsatz von AI gebaut sind):
  nur in einer eigenen, separaten Sektion, nie in den Hauptlisten. Gemeint sind LLMs,
  Agenten, Chatbots sowie Generatoren für Bilder, Musik und Video. Klassisches
  maschinelles Lernen zählt nicht dazu. Die genaue
  Abgrenzung steht in `docs/bewertung.md`.
- **AI als Werkzeug** (mit AI geschriebener Code): führt zu einer Abwertung, aber nicht
  zum Ausschluss.
- **Zielgruppe der Funde**: aufstrebende Projekte mit viel Aufmerksamkeit in letzter Zeit,
  ohne AI-Slop. Sowohl mehrere Contributors als auch kontinuierliche Arbeit einer
  einzelnen Person zählen positiv.
- **„Aufstrebend“**: Mischung aus absolutem und relativem Wachstum, z. B. Sternzuwachs
  der letzten 14 Tage im Verhältnis zur bisherigen Größe, mit Mindestschwelle (60 neue
  Sterne). Kleiner Bonus für neue Projekte.
- **Mindestens 14 Tage Entwicklung**: Ein Repo wird erst gezeigt, wenn zwischen seinem
  Anlegen und dem letzten Push auf GitHub 14 Tage liegen. Das hält Köder-Kampagnen
  fern, die GitHub meist nach Tagen löscht. Das Sternfenster ist deshalb ebenfalls 14
  Tage lang, damit die Sterne der ersten Tage nicht verloren gehen.
- **Vorgeschichte des Besitzers**: Bonus je Monat Kontoalter und je anderem Projekt, an
  dem der Besitzer mitwirkt. Follower zählen bewusst nicht: Nicht jeder Entwickler
  sammelt Leute um sich.
- **Wiederholungen**: Ein gezeigtes Repo ist 30 Tage gesperrt. Die Sperre wird aus den
  gespeicherten Ausgaben abgeleitet.
- **Vielfalt**: pro Sektion höchstens 4 Repos je Programmiersprache und 2 je Besitzer.
- **Themen**: nicht festgelegt, Interessen ändern sich. Ausnahmen sind die folgenden
  Vorlieben.
- **Plattform**: Projekte für Windows −10 Punkte, für macOS oder iOS −10, für Linux +20.
  Nennt ein Projekt auch Linux, entfallen die Abzüge.
- **Emulatoren und Portierungen für Spielkonsolen** (PlayStation, Nintendo, Xbox,
  Dreamcast, alle Generationen): −50 Punkte.
- **Unerwünschte Themen**: Roblox wird ausgeschlossen (bis 13.12.2026: −50 Punkte, das
  reichte an Tagen mit weniger als 20 Repos nicht).
- **Ausschlüsse**: Forks, archivierte Repos, Spiegel, Repos ohne eigentlichen Code
  (Linksammlungen, Tutorials, Material zur Vorbereitung auf Bewerbungsgespräche,
  Dotfiles, Prompt-Sammlungen), Köder für Schadsoftware, Anzeichen für Raubkopie
  (freigeschaltete Premium-Funktionen, Konsolen-Jailbreaks, Stream-Add-ons), Ports und
  Recompiles von Konsolenspielen, unerwünschte Themen und Kryptowährungen. Dazu
  Kopien: dasselbe Projekt unter mehreren Besitzern (gleicher Name, gleiche
  Beschreibung, gleiche Beschreibung und Topics oder gleiches README). Sind sie fast
  gleichzeitig angelegt, fliegen alle raus. Ist eines
  mindestens 7 Tage älter, bleibt es als Original.
- **Sprache**: nur Repos mit deutscher oder englischer Beschreibung und README.
- **Transparenz**: Jede Auf- oder Abwertung wird beim Eintrag begründet, in einem
  aufklappbaren Bereich „Warum Platz …?“. Zuerst war das ein (i) mit Tooltip, der mit
  Tastatur und auf dem Telefon schlecht erreichbar war.
- **Ausgabe**: statische Website plus RSS-Feed, täglich 20 Repos in der Hauptliste und
  20 in der separaten AI-Sektion. Archiv frühere Tage, zum Durchblättern.
- **Community-Ausgaben**: eigene Such-, Erhebungs-, OSS-Filter- und Publikationsläufe
  für HN (täglich) und die Foren (wöchentlich: Lobsters, Lemmy, Mastodon). Die
  Plattform-Punkte bestimmen die Rangfolge, in den Foren ihr Vielfaches der Schwelle
  der jeweiligen Herkunft. Es zählen nur Projekte aus dem ersten Beitrag, nie aus
  Antworten. Projekte gelangen nicht in die GitHub-Bewertung. Projekt-Websites werden zu
  öffentlichen Repos auf GitHub, GitLab und Gitea-/Forgejo-kompatiblen Instanzen
  verfolgt.
- **Hosting**: GitHub Pages mit GitHub Actions, täglicher Lauf per Cron. Das Repo ist
  `ZyanKLee/explore-gh`, die Seite liegt unter `www.argonet.de` (bis 22.12.2026
  `zyanklee.github.io/explore-gh/`; die Feed-Kennungen behalten diese Adresse). Die
  Workflows beschreibt `docs/veroeffentlichung.md`.
- **Token**: klassischer personal access token ohne Scopes (damit ist alles geprüft).
- **Technik**: Python. Gerendert wird mit Pelican (Jinja2-Vorlagen, eigenes Theme).
  Jeder Tag ist ein Artikel, die AI-Sektion läuft als eigene Kategorie und bekommt
  damit einen eigenen Feed.
- **Architektur**: zwei getrennte Schritte.
  1. Ein eigenständiges Sammelskript, technisch unabhängig von Pelican. Es fragt die
     APIs ab, speichert Momentaufnahmen und bewertet die Repos. Pro Tag schreibt es
     eine Ergebnisdatei.
  2. Pelican rendert nur aus diesen Dateien, ohne API-Zugriffe.
  Die Ergebnisse vergangener Tage werden nie neu berechnet.
- **Klassifizierung**: Rang und Sektion bestimmt ein Regelsystem. Ein LLM darf nur beim
  Gegenlesen eingreifen.
- **Gegenlesen**: Seit dem 15.11.2026 liest die Copilot-CLI die Repos gegen, die in der
  Ausgabe landen würden (rund 40 am Tag, nie die ganze Sammlung), seit dem 8.12.2026
  ebenso die der HN- und Foren-Ausgaben. Sie kann ein Repo
  herausnehmen: bei Verdacht auf Schadsoftware, Umgehen von Kopierschutz oder DRM,
  Betrug, bei Portierungen und Recompiles fremder Spiele, bei Downloadern für Video-,
  Musik- und Social-Media-Plattformen, beim Umgehen von Schutzmaßnahmen oder Grenzen
  eines Dienstes, oder wenn es kein eigenes Softwareprojekt ist. Beteuerungen im README
  („nur ein Player“, „bring your own dump“) zählen nicht, der Zweck entscheidet. Und sie
  kann ein Repo mit AI als Thema aus der Hauptliste in die AI-Sektion verschieben, nie
  umgekehrt. Den Rang bestimmt sie nicht. Im Zweifel bleibt alles, wie die Regeln es
  sagen. Fällt Copilot aus, erscheint die Ausgabe ohne Gegenlesen. Reichen die Runden
  nicht, erscheint nur, was Copilot gelesen hat. GitHub Models ist seit
  dem 30.07.2026 eingestellt und keine Alternative.
- **Zurückziehen**: Ausgaben bleiben unveränderlich. Ein Repo, das nicht hätte
  erscheinen dürfen, trägt der Inhaber in `data/withdrawn.json` ein. Die Seite lässt es
  dann ohne Hinweis weg, die Einträge darunter rücken auf, neue Ausgaben zeigen es nie
  wieder. Eine überholte Projektwebsite korrigiert er in `data/corrections.json`, die
  Seite zeigt dann die neue Adresse (Issue #20).
- **Kein Feedback- oder Personalisierungsmechanismus**, um Interessensblasen zu vermeiden.

## Domain-Driven Design

Code und Bezeichner sind auf Englisch, das Glossar verbindet sie mit den deutschen Begriffen.

### Bounded Contexts

- **Acquisition**: Kandidaten finden, APIs abfragen, Ergebnisse in `Snapshot`s übersetzen.
  API-Formate gelangen nie in die Domäne.
- **Community Trending**: Storys einer Plattform (HN, Foren) finden, ihre Links zu
  öffentlichen Forge-Repos auflösen und eigene Ausgaben je Plattform kuratieren. Alle
  Plattformen folgen denselben Regeln und unterscheiden sich in ihrer `Platform`.
  Getrennt von den GitHub-`Snapshot`s.
- **Assessment** (Core): Signale, Ausschlüsse, Sektion, Punktzahl
- **Curation** (Core): tägliche `Edition` mit Sperre, Vielfaltsregel, Gegenlesen und Top 20.
  Sperre, Vielfaltsregel und Gegenlesen gelten ebenso für die Community-Ausgaben
  (`domain/curation.py`).
- **Publication**: Seitenmodell (reine Funktionen) plus dünne Pelican-Anbindung. Kennt
  nur das JSON-Format der Ausgaben.

### Glossar

| Begriff | Code | Bedeutung |
|---|---|---|
| Repo | `Repo`, `RepoId` | GitHub-Repository als Kandidat, Identität `owner/name` |
| Plattform (Community) | `Platform`, `HN`, `FORUMS`, `LOBSTERS` | Eine Liste mit eigenen Ausgaben: Kürzel für Adressen und Ordner, Name, Adresse der Diskussion, täglich oder wöchentlich. `LOBSTERS` nur noch fürs Archiv. |
| Story | `Story` | Beitrag auf einer Plattform: Titel, Link, Punkte, Kommentare, Diskussion; in den Foren dazu Herkunft und Links im ersten Beitrag (`links`) |
| Herkunft | `Origin` | Woher eine Story der Foren-Liste stammt (Lobsters, eine Lemmy-Community, ein Mastodon-Hashtag), mit Schwelle (`min_points`) und Bezugsgröße (`reference_points`) |
| Vielfaches der Schwelle | `Story.relative_points` | Punkte geteilt durch die Bezugsgröße der Herkunft, bestimmt die Rangfolge der Foren |
| Erster Beitrag | `Story.links`, `found_in_post` | Nur er zählt, nie Antworten. Links in seinem Text brauchen einen Bezug zur Story. |
| Community-Projekt | `CommunityProject` | öffentliches, von einer Story verlinktes Softwareprojekt samt Forge-Fakten; verlinken es mehrere Storys, gewinnt die mit dem höchsten Rang, die übrigen stehen in `other_stories` |
| Community-Ausgabe | `CommunityEdition`, `edition_day` | Auswahl eines Tages (bei den Foren: einer Woche, sie gehört zum Montag) auf einer Plattform, je Sektion bis zu 20 Projekte |
| Community-Kurator | `CommunityCurator` | Auswahlregeln der HN- und Foren-Ausgaben, die Rangfolge geben die Punkte der Plattform vor |
| Bezug zur Story | `relates_to_story`, `shared_words` | ein auf einer Website gefundenes Repo teilt Wörter mit Titel, Hostname oder Pfad der Story; das Repo mit den meisten gewinnt |
| Kandidat | `Candidate` | Repo, das eine Quelle heute gefunden hat, samt Sternzahl, falls die Quelle sie kennt |
| Momentaufnahme | `Snapshot` | Alles, was zu einem Zeitpunkt über ein Repo gesammelt wurde. `facts_at` sagt, wann die Fakten zuletzt von GitHub kamen. |
| Sternverlauf | `StarHistory` | Neue Sterne je Tag über 35 Tage. `gained()` ist der Gewinn der letzten 14 Tage. |
| Commit | `Commit` | Zeitpunkt, Autor, Bot ja/nein, Co-Autoren, erste Zeile der Nachricht |
| Kandidatenquelle | `CandidateSource` | Liefert Kandidaten für einen Tag |
| Signal | `Signal` | Beobachtete Tatsache mit Gewicht und Begründung (Text für „Warum Platz …?“ auf der Seite) |
| Aufstieg | `Momentum` | Aktueller Zugewinn an Aufmerksamkeit, aus der Momentaufnahme abgeleitet |
| AI-Thema | `AiFocus` | Repo existiert für den Einsatz von AI und kommt in die AI-Sektion |
| AI-Mithilfe | `AiAssistance` | Hinweise auf AI-geschriebenen Code, führt nur zur Abwertung |
| Ausschluss | `Exclusion` | Grund, ein Repo ganz zu entfernen |
| Rückzug | `Withdrawal`, `withdrawn` | Vom Inhaber nach der Veröffentlichung zurückgenommenes Repo: verschwindet ohne Hinweis von der Seite, in neuen Ausgaben ausgeschlossen |
| Kopie | `CopyCheck` | Dasselbe Projekt unter mehreren Besitzern, erkannt an Name, Beschreibung, Topics oder README. Braucht alle Repos eines Tages, nicht nur eine Momentaufnahme. |
| Substanz | `SubstanceCheck` | Hinweise auf echte Arbeit und echtes Interesse: Team, Kontinuität, Issues. Dazu die Gegenprobe zu gekauften Sternen. |
| Vorgeschichte des Besitzers | `OwnerHistory` | Alter des Besitzerkontos und Mitwirkung an anderen Projekten. Wertet auf, fehlt bei Wegwerfkonten. |
| Plattform (Betriebssystem) | `PlatformPreference` | Vorliebe des Inhabers: Linux wertet auf, Windows und Apple werten ab |
| Gegenlesen | `Reviewer`, `Review` | Ein Sprachmodell liest die Repos, die gezeigt würden, und ordnet jedes einer Kategorie zu. `ok` bleibt, `ai_focus` verschiebt in die AI-Sektion, alles andere schließt aus. |
| Bewertung | `Assessment` | Sektion, Punktzahl, Signale, ggf. Ausschluss. Die Punktzahl ist die Summe der Signalgewichte. Erzeugt vom `Assessor`. |
| Tageswert | `DailyRecord` | Was von einer Bewertung dauerhaft bleibt: Zahlen, Urteil, Rang. Ohne Texte, Commits und Personen. |
| Sektion | `Section` | `MAIN` oder `AI` |
| Ausgabe | `Edition` | Auswahl eines Tages, je Sektion bis zu 20 `Entry`s. Unveränderlich nach Veröffentlichung. |
| Sperre | `in_cooldown`, `COOLDOWN_DAYS` | 30 Tage, wird aus vergangenen Ausgaben abgeleitet, nicht separat gespeichert. Gilt auch nach Umzug oder Umbenennung (gleicher Anlegezeitpunkt). HN und Foren sperren je aus ihren eigenen Ausgaben. |
| Vielfaltsregel | `varied`, `MAX_PER_LANGUAGE`, `MAX_PER_OWNER` | Pro Sektion höchstens 4 Einträge je Programmiersprache und 2 je Besitzer, ebenso in den HN- und Foren-Ausgaben |

Persistenz-Abstraktionen heißen `…Store`, nicht „Repository“, weil „Repo“ schon das
GitHub-Repository bezeichnet.

### Projektspezifische Regeln

- Aggregate: `Edition` und `CommunityEdition`. Sie prüfen ihre Invarianten selbst:
  höchstens 20 pro Sektion, Vielfaltsregel, keine Duplikate. Die `Edition` trägt die
  Statistik des Tages (`EditionStats`).
- Ports: `CandidateSource`, `RepoSource`, `SnapshotStore`, `CollectionStatusStore`,
  `DailyRecordStore`, `EditionStore`, `Reviewer`, `Clock`, dazu für die Community-Listen
  `StorySource`, `ProjectResolver`, `CommunityEditionStore`, `CommunityReviewer`, dazu
  `WithdrawalStore`.
  Adapter melden Ausfälle als `SourceUnavailable`.
- `domain/` ist frei von Ein- und Ausgabe. Die aktuelle Zeit kommt nur über `Clock`.
- Schwellenwerte, Gewichte und Keyword-Listen stehen als benannte Konstanten in der
  Domäne.
- Jedes Signal trägt seine Begründung selbst. Das Theme rendert sie nur.

### Struktur

```plaintext
src/explore_gh/{domain,application,adapters,publication}/
                       # publication/ enthält auch Pelican-Plugin und theme/
docs/                  # Konzepte mit Stand und Geplantem: datensammlung.md (Acquisition),
                       # bewertung.md (Assessment), ausgabe.md (Curation),
                       # community.md (Community Trending), veroeffentlichung.md
                       # (Publication), langzeitdaten.md
data/                  # editions/ (versioniert), snapshots/ (Arbeitsdaten, 14 Tage),
                       # history/ (versioniert), hn-editions/, forums-editions/ und
                       # lobsters-editions/ (Archiv), alle versioniert
tests/unit/            # Domäne, Use Cases, Seitenmodell, Kommandozeile
tests/integration/     # Adapter gegen nachgestellte Antworten (fixtures/), Dateiformate,
                       # Website, dazu die Regeln gegen die Beispielsammlung (fixtures/labelled/)
checks/                # Hilfsskripte: Regeländerungen vergleichen, Beispielsammlung erzeugen
```

## Test-Driven Development

- `pytest`, streng nach TDD. Bugfixes beginnen mit einem reproduzierenden Test.
- Testnamen verwenden die Begriffe aus dem Glossar.
- Ports werden durch In-Memory-Fakes ersetzt statt durch Mocks. Tests verwenden eine
  feste `Clock`.
- Die Testsuite greift nie live auf APIs zu. Live-Tests nur mit `@pytest.mark.live`.
- Jede Bewertungsregel wird in beide Richtungen getestet (greift / greift nicht),
  einschließlich ihrer Begründung.
- Was eine Regeländerung an echten Daten bewirkt, zeigt `checks/compare_rules.py`. Die
  Zahlen gehören in die Begründung der Änderung in `docs/bewertung.md`.
- Stil: `ruff`, Regeln in `pyproject.toml`, Version in `tests.yml`. Zeilen bis 100 Zeichen.
