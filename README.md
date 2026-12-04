# Movie recommendation based on video games

We want to explore 2 data sources, one for video games, https://api-docs.igdb.com/?kotlin#release-date-status (json format -> transformed: XML format) . The other one for movies is https://www.themoviedb.org with a json format.

As IGDB is an english database we will call TMDB in english to have the same language.

---

## 1. TMDB

We have 3 different calls depending on the data: movies, tv shows and genres. For movies and tv shows, we keep the 1000 most popular (at least 200 votes) plus the ones tagged `based on video game`. ~2800 works in total.

The JSON files produced by `fetch_tmdb.py` are saved in the `thesaurus/` directory.

### Movie fields

The `movie.json` export contains the fields below, filtered in `fetch_tmdb.py`.

| Category | Fields |
| --- | --- |
| Identification | `id`, `title`, `original_title`, `original_language` |
| Description | `overview`, `tagline` |
| Release dates and status | `release_date`, `runtime`, `status` |
| Classification | `genres` (id, name), `keywords.keywords` (id, name) |
| Series | `belongs_to_collection` (id, name) |
| Cast and crew | `credits.cast` (name, character, order), `credits.crew` (name, job) |
| Companies | `production_companies`, `production_countries` |
| Ratings and popularity | `vote_average`, `vote_count`, `popularity` |
| Box office | `budget`, `revenue` |
| External references | `external_ids` (imdb_id, wikidata_id) |

### Tv show fields

The `tv.json` export contains the fields below, filtered in `fetch_tmdb.py`.

| Category | Fields |
| --- | --- |
| Identification | `id`, `name`, `original_name`, `original_language`, `origin_country` |
| Description | `overview` |
| Release dates and status | `first_air_date`, `last_air_date`, `status` |
| Seasons | `number_of_seasons`, `number_of_episodes` |
| Classification | `genres` (id, name), `keywords.results` (id, name) |
| Cast and creators | `aggregate_credits.cast` (name, roles.character, order), `created_by` |
| Companies | `networks` |
| Ratings and popularity | `vote_average`, `vote_count`, `popularity` |
| External references | `external_ids` (imdb_id, wikidata_id) |

### Genres

The `genres_movie.json` and `genres_tv.json` exports contain the genre lists (id, name).

| Type | Genres |
| --- | --- |
| Movies | Action, Adventure, Animation, Comedy, Crime, Documentary, Drama, Family, Fantasy, History, Horror, Music, Mystery, Romance, Science Fiction, TV Movie, Thriller, War, Western |
| Tv shows | Action & Adventure, Animation, Comedy, Crime, Documentary, Drama, Family, Kids, Mystery, News, Reality, Sci-Fi & Fantasy, Soap, Talk, War & Politics, Western |


## 2. IGDB

### Game fields

By default, `thesaurus/games.xml` contains the 3,000 highest-ranked games with available details, ordered by the IGDB Visits PopScore. This score measures visits to game pages on IGDB. The table lists the 51 game fields observed in the export. [IGDB PopScore documentation](https://api-docs.igdb.com/#popscore)

The default export expands direct relationships such as platforms and release dates with `field.*`. Genres and themes remain ID references. It excludes covers, artwork, screenshots, videos, logos, and character portraits from games and linked records. The export also omits checksums, executable records, and slugs. [IGDB field expansion documentation](https://api-docs.igdb.com/#expander)

| Category | Fields |
| --- | --- |
| Identification | `id`, `name`, `alternative_names`, `url` |
| Description | `summary`, `storyline` |
| Release dates and status | `first_release_date`, `release_dates`, `game_status`, `status` |
| Classification | `game_type`, `genres`, `themes`, `keywords`, `tags` |
| Platforms and technology | `platforms`, `game_engines` |
| Gameplay | `game_modes`, `multiplayer_modes`, `player_perspectives` |
| Age ratings and localization | `age_ratings`, `language_supports`, `game_localizations` |
| Companies and series | `involved_companies`, `collections`, `franchise`, `franchises` |
| Bundles and expansions | `bundles`, `dlcs`, `expansions`, `standalone_expansions`, `expanded_games` |
| Versions and ports | `parent_game`, `version_parent`, `version_title`, `remakes`, `remasters`, `ports` |
| Other related games | `forks`, `similar_games` |
| External references | `websites`, `external_games` |
| User ratings and interest | `rating`, `rating_count`, `hypes` |
| Critic and combined ratings | `aggregated_rating`, `aggregated_rating_count`, `total_rating`, `total_rating_count` |
| Record metadata | `created_at`, `updated_at` |

### Linked record fields

This table lists the fields observed inside linked records in `thesaurus/games.xml`. Field availability varies by record.

| Game field | Fields inside the linked record |
| --- | --- |
| `age_ratings` | `id`, `organization`, `rating_category`, `rating_content_descriptions`, `synopsis` |
| `alternative_names` | `id`, `comment`, `game`, `name` |
| `collections` | `id`, `as_child_relations`, `as_parent_relations`, `created_at`, `games`, `name`, `type`, `updated_at`, `url` |
| `external_games` | `id`, `category`, `countries`, `created_at`, `external_game_source`, `game`, `game_release_format`, `media` (legacy release format), `name`, `platform`, `uid`, `updated_at`, `url`, `year` |
| `franchise`, `franchises` | `id`, `created_at`, `games`, `name`, `updated_at`, `url` |
| `game_engines` | `id`, `companies`, `created_at`, `description`, `name`, `platforms`, `updated_at`, `url` |
| `game_localizations` | `id`, `created_at`, `game`, `name`, `region`, `updated_at` |
| `game_modes`, `keywords`, `player_perspectives` | `id`, `created_at`, `name`, `updated_at`, `url` |
| `game_status` | `id`, `created_at`, `status`, `updated_at` |
| `game_type` | `id`, `created_at`, `type`, `updated_at` |
| `involved_companies` | `id`, `company`, `created_at`, `developer`, `game`, `porting`, `publisher`, `supporting`, `updated_at` |
| `language_supports` | `id`, `created_at`, `game`, `language`, `language_support_type`, `updated_at` |
| `multiplayer_modes` | `id`, `campaigncoop`, `dropin`, `game`, `lancoop`, `offlinecoop`, `offlinecoopmax`, `offlinemax`, `onlinecoop`, `onlinecoopmax`, `onlinemax`, `platform`, `splitscreen` |
| `platforms` | `id`, `abbreviation`, `alternative_name`, `created_at`, `generation`, `name`, `platform_family`, `platform_type`, `summary`, `updated_at`, `url`, `versions`, `websites` |
| `release_dates` | `id`, `created_at`, `date`, `date_format`, `game`, `human`, `m`, `platform`, `release_region`, `status`, `updated_at`, `y` |
| `websites` | `id`, `game`, `trusted`, `type`, `url` |

The following relations contain game records with fields returned by `/games`. [Game fields](#game-fields)

- `bundles`, `dlcs`, `expanded_games`, `expansions`, `standalone_expansions`
- `parent_game`, `version_parent`, `ports`, `remakes`, `remasters`
- `forks`, `similar_games`

### Genre, theme and franchise catalogs

The default export writes `thesaurus/genres.xml`, `thesaurus/themes.xml` and `thesaurus/franchises.xml` beside `thesaurus/games.xml`. The catalogs contain the IDs and names returned by IGDB's `/genres`, `/themes` and `/franchises` endpoints.

| Game reference | Catalog ID | Catalog label |
| --- | --- | --- |
| `/games/game/genres/item` | `/genres/genre/id` | `/genres/genre/name` |
| `/games/game/themes/item` | `/themes/theme/id` | `/themes/theme/name` |
| `/games/game/franchise/id` | `/franchises/franchise/id` | `/franchises/franchise/name` |
| `/games/game/franchises/item` | `/franchises/franchise/id` | `/franchises/franchise/name` |

Use these paths for RML joins. Keep genre and theme IDs in distinct namespaces. The catalogs supply source labels, and the RML mappings can link the resulting IGDB resources to the corresponding SKOS concepts or other mapped resources.

### Characters

The default export writes `thesaurus/characters.xml` beside `thesaurus/games.xml`. It contains one record per character returned by `/characters` for the selected games. Match IDs in `characters/character/games/item` to `games/game/id` to join the files. The query expands character gender and species records when available. [IGDB character documentation](https://api-docs.igdb.com/#character)

Each character entry starts with `<id>` and `<name>`. An empty `<name />` indicates that IGDB supplied no name for that character.

| Category | Character fields |
| --- | --- |
| Identification | `id`, `name`, `akas`, `url` |
| Description | `description`, `character_gender`, `character_species` |
| Associated games | `games` |
| Record metadata | `created_at`, `updated_at` |

| Character field | Fields inside the linked record |
| --- | --- |
| `character_gender`, `character_species` | `id`, `name`, `created_at`, `updated_at` |

## 3. Thesaurus

### Field mapping

| TMDB movies | TMDB tv shows | IGDB games | Link |
| --- | --- | --- | --- |
| `title`, `original_title` | `name`, `original_name` | `name`, `alternative_names` | Same work or franchise |
| `belongs_to_collection.name` | - | `franchise`, `franchises`, `collections` | Franchise |
| `credits.cast.character` | `aggregate_credits.cast.roles.character` | `character.name` in `characters.xml` | Character |
| `genres` | `genres` | `themes` | Genre / theme |
| `genres` (Adventure, Music) | `genres` (Action & Adventure) | `genres` (Adventure, Music) | Genre |
| `keywords.keywords` | `keywords.results` | `keywords` | Motif (zombies, magic...) |
| `production_companies` | `networks` | `involved_companies` | Company (Nintendo...) |
| `vote_average`, `vote_count` | `vote_average`, `vote_count` | `total_rating`, `total_rating_count` | Rating comparison |
| `overview` | `overview` | `summary`, `storyline` | Text similarity |

### Genre mapping

| TMDB genre | IGDB |
| --- | --- |
| Horror | theme Horror |
| Science Fiction, Sci-Fi & Fantasy | theme Science fiction |
| Fantasy, Sci-Fi & Fantasy | theme Fantasy |
| Action, Action & Adventure | theme Action |
| Adventure, Action & Adventure | genre Adventure |
| Comedy | theme Comedy |
| Drama | theme Drama |
| Mystery | theme Mystery |
| Romance | theme Romance |
| Thriller | theme Thriller |
| War, War & Politics | theme Warfare |
| History | theme Historical |
| Kids, Family | theme Kids |
| Documentary | theme Non-fiction |
| Music | genre Music |
| Animation, Crime, Western, TV Movie, News, Reality, Soap, Talk | - |
| - | themes Survival, Stealth, Sandbox, Open world, 4X, Party, Business, Educational |

### Schema 

The schema was created with Canva and you can access by this link : https://canva.link/u2lwrfb3x28ui00

## 4. Competency questions

The 3 questions are about recommendations between video games and movies or tv shows. The queries are in the `thesaurus/` directory. To run them, load `data.ttl`, `thesaurus/thesaurus.ttl`, `thesaurus/alignments.ttl` and `thesaurus/keywords.ttl` in Corese.

All the links between TMDB and IGDB use `skos:closeMatch`:

| Link | TMDB | IGDB |
| --- | --- | --- |
| Genre | genre `skos:closeMatch` thesaurus concept | genre or theme `skos:closeMatch` same concept |
| Keyword | keyword `skos:closeMatch` IGDB keyword | keyword |
| Franchise | collection `skos:closeMatch` IGDB franchise | franchise |

### Question 1

**I like the last Resident Evil game, which movies could I like?**

File: `cq1_resident_evil_films.rq`

The last Resident Evil game released is Resident Evil Requiem (2026). The query first finds the game by its name. Then there is one block per link, joined with `UNION`:

- franchise: the game franchise, the TMDB collection aligned on it, and the movies of this collection
- genre: the game genres, their thesaurus concepts, and the movies with a genre aligned on the same concept
- keyword: the game keywords, the TMDB keywords aligned on them, and the movies with these keywords

Each block gives one row per movie and common point, with its points in `?pts`. The query adds the points of each movie with `SUM`.

The release date is not in the mapping, so the game is selected by its name.

Each movie gets a score:

| Common point | Points |
| --- | --- |
| Same franchise | 10 |
| Each common genre or keyword | 1 |

The franchise is worth 10 so the movies of the franchise are always first.

| Movie | Common points | Score |
| --- | --- | --- |
| Resident Evil: Afterlife | Resident Evil, Horror, Action, Adventure | 13 |
| Resident Evil | Resident Evil, Horror, Action | 12 |
| Train to Busan | Horror, Action, Adventure, survival horror | 4 |

### Question 2

**I like action and adventure video games, which tv shows could be good for me?**

File: `cq2_action_adventure_series.rq`

The IGDB action and adventure games are aligned on the thesaurus group `t:action_and_adventure`. The query takes this group and its children (Action, Adventure, Survival, Stealth) with `skos:broader*`. Then there is one block per link, joined with `UNION`:

- genre: the tv shows with a genre aligned on one of these concepts
- keyword: the keywords under these concepts in `keywords.ttl`, and the tv shows with these keywords

Each common genre or keyword gives 1 point. The query adds the points of each tv show with `SUM`.

| Tv show | Common points | Score |
| --- | --- | --- |
| SPY x FAMILY | Action & Adventure, Adventure, Action, assassin, espionage, spy | 6 |
| Naruto | Action & Adventure, Adventure, Action, martial arts, ninja | 5 |
| Black Lagoon | Action & Adventure, Adventure, Action, mercenary, pirate | 5 |

### Question 3

**I like horror movies, which video games could I play?**

File: `cq3_horror_films_games.rq`

It is the same logic as question 2, but for games. The TMDB horror movies are aligned on the thesaurus concept `t:horror`. The query takes this concept with `skos:broader*`. Then there is one block per link, joined with `UNION`:

- genre: the games with a genre or theme aligned on `t:horror`
- keyword: the keywords under `t:horror` in `keywords.ttl` (survival horror, psychological horror, gore, vampire, monster), and the games with these keywords

Each common genre or keyword gives 1 point. The query adds the points of each game with `SUM`.

| Game | Common points | Score |
| --- | --- | --- |
| Silent Hill | Horror, monster, survival horror, psychological horror, gore | 5 |
| Alien: Isolation | Horror, survival horror, psychological horror, gore | 4 |
| Resident Evil 4 | Horror, survival horror, psychological horror, gore | 4 |
