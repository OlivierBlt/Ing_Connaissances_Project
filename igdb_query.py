"""Interroge IGDB et enregistre la réponse en XML (sans dépendance externe)."""

import argparse
from itertools import count
import json
import os
from pathlib import Path
from shutil import copy2
import sys
from tempfile import NamedTemporaryFile, TemporaryDirectory, gettempdir
from time import sleep
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen
import xml.etree.ElementTree as ET


GAME_RELATIONS = (
    "age_ratings", "alternative_names", "bundles", "collection", "collections",
    "dlcs", "expanded_games", "expansions",
    "external_games", "forks", "franchise", "franchises", "game_engines",
    "game_localizations", "game_modes", "game_status", "game_type",
    "involved_companies", "keywords", "language_supports", "multiplayer_modes",
    "parent_game", "platforms", "player_perspectives", "ports", "release_dates",
    "remakes", "remasters", "similar_games", "standalone_expansions",
    "version_parent", "websites",
)
GAME_EXCLUDED_FIELDS = ("artworks", "checksum", "cover", "executables", "screenshots", "slug", "videos")
CHARACTER_EXCLUDED_FIELDS = ("checksum", "mug_shot", "slug")
EXCLUDED_FIELDS = {*GAME_EXCLUDED_FIELDS, *CHARACTER_EXCLUDED_FIELDS, "logo", "platform_logo"}
GAME_FIELDS = (
    "fields *," + ",".join(f"{relation}.*" for relation in GAME_RELATIONS)
    + "; exclude " + ",".join(GAME_EXCLUDED_FIELDS) + ";"
)
CHARACTER_FIELDS = (
    "fields id,name,akas,country_name,description,games,created_at,updated_at,url,"
    "character_gender.*,character_species.*;"
)
# Le type 1 correspond au score IGDB Visits.
POPULARITY_QUERY = "fields game_id; where popularity_type = 1; sort value desc;"
DEFAULT_LIMIT = 3000
PAGE_SIZE = 500
GAME_BATCH_SIZE = 100  # Les relations développées augmentent la taille des réponses.


def load_credentials():
    """Lit les deux identifiants sans les afficher ni modifier le fichier .env."""
    values = {}
    env_path = Path(__file__).resolve().with_name(".env")
    if env_path.exists():
        for line in env_path.read_text(encoding="utf-8-sig").splitlines():
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            if line.startswith("export "):
                line = line[7:]
            key, separator, value = line.partition("=")
            if separator:
                values[key.strip()] = value.strip().strip("\"'")
    credentials = {}
    for key in ("client_id", "client_secret"):
        credentials[key] = os.environ.get(key) or values.get(key)
        if not credentials[key]:
            raise ValueError(f"Variable {key} manquante dans .env.")
    return credentials


def post_json(url, data, headers):
    request = Request(url, data=data, headers=headers, method="POST")
    with urlopen(request, timeout=30) as response:
        return json.load(response)


def fetch_igdb_list(endpoint, query, headers):
    items = post_json(f"https://api.igdb.com/v4/{endpoint}", query.encode("utf-8"), headers)
    if not isinstance(items, list):
        raise ValueError("Réponse IGDB inattendue : une liste était attendue.")
    return items


def iter_characters(game_ids, headers):
    exported_ids = set()
    for start in range(0, len(game_ids), GAME_BATCH_SIZE):
        batch = game_ids[start:start + GAME_BATCH_SIZE]
        ids_filter = ",".join(map(str, batch))
        for offset in count(0, PAGE_SIZE):
            sleep(0.25)
            characters = fetch_igdb_list(
                "characters",
                f"{CHARACTER_FIELDS} where games = ({ids_filter}); sort id asc; limit {PAGE_SIZE}; offset {offset};",
                headers,
            )
            for character in characters:
                character_id = character["id"]
                if character_id not in exported_ids:
                    exported_ids.add(character_id)
                    record = {"id": character_id, "name": character.get("name"), **character}
                    remove_excluded_fields(record)
                    yield record
            if len(characters) < PAGE_SIZE:
                break


def remove_excluded_fields(value):
    if isinstance(value, dict):
        for field in EXCLUDED_FIELDS & value.keys():
            del value[field]
        for child in value.values():
            remove_excluded_fields(child)
    elif isinstance(value, list):
        for child in value:
            remove_excluded_fields(child)


def iter_games(query, headers):
    if query is not None:
        yield from fetch_igdb_list("games", query, headers)
        return

    exported_ids = set()
    offset = 0
    while True:
        if offset:
            sleep(0.25)  # IGDB autorise quatre requêtes par seconde.
        ranking = fetch_igdb_list(
            "popularity_primitives",
            f"{POPULARITY_QUERY} limit {PAGE_SIZE}; offset {offset};",
            headers,
        )
        game_ids = list(dict.fromkeys(
            entry["game_id"] for entry in ranking if entry["game_id"] not in exported_ids
        ))
        for start in range(0, len(game_ids), GAME_BATCH_SIZE):
            batch = game_ids[start:start + GAME_BATCH_SIZE]
            sleep(0.25)
            ids_filter = ",".join(map(str, batch))
            details = fetch_igdb_list(
                "games", f"{GAME_FIELDS} where id = ({ids_filter}); limit {len(batch)};", headers,
            )
            by_id = {game["id"]: game for game in details}
            for game_id in batch:
                if game_id in by_id:
                    exported_ids.add(game_id)
                    game = by_id[game_id]
                    remove_excluded_fields(game)
                    yield game
                    if len(exported_ids) == DEFAULT_LIMIT:
                        return
        if len(ranking) < PAGE_SIZE:
            return
        offset += PAGE_SIZE


def build_xml(key, value):
    element = ET.Element(key)
    if isinstance(value, dict):
        for child_key, child_value in value.items():
            element.append(build_xml(child_key, child_value))
    elif isinstance(value, list):
        for item in value:
            element.append(build_xml("item", item))
    elif value is not None:
        element.text = str(value).lower() if isinstance(value, bool) else str(value)
    return element


def write_xml(output, root_tag, item_tag, records):
    count = 0
    temporary_path = None
    try:
        with NamedTemporaryFile(mode="wb", dir=output.parent, delete=False) as stream:
            temporary_path = Path(stream.name)
            stream.write(f"<?xml version='1.0' encoding='utf-8'?>\n<{root_tag}>\n".encode("utf-8"))
            for count, record in enumerate(records, 1):
                element = build_xml(item_tag, record)
                ET.indent(element, space="  ", level=1)
                stream.write(b"  " + ET.tostring(element, encoding="utf-8") + b"\n")
            stream.write(f"</{root_tag}>\n".encode("utf-8"))
        temporary_path.replace(output)
    finally:
        if temporary_path is not None:
            temporary_path.unlink(missing_ok=True)
    return count


def iter_catalog(endpoint, headers):
    for offset in count(0, PAGE_SIZE):
        sleep(0.25)
        records = fetch_igdb_list(
            endpoint,
            f"fields id,name; sort id asc; limit {PAGE_SIZE}; offset {offset};",
            headers,
        )
        yield from records
        if len(records) < PAGE_SIZE:
            return


def write_default_exports(games_output, headers):
    game_ids = []

    def track_game_ids():
        for game in iter_games(None, headers):
            game_ids.append(game["id"])
            yield game

    # Préfère le dossier temporaire système s'il permet un remplacement sur le même volume.
    staging_parent = None if Path(gettempdir()).stat().st_dev == games_output.parent.stat().st_dev else games_output.parent
    with TemporaryDirectory(dir=staging_parent) as directory:
        staging = Path(directory)
        game_count = write_xml(staging / "games.xml", "games", "game", track_game_ids())
        characters = sorted(iter_characters(game_ids, headers), key=lambda character: character["id"])
        exports = [
            ("characters.xml", games_output.with_name("characters.xml"),
             write_xml(staging / "characters.xml", "characters", "character", characters)),
        ]
        for endpoint, tag in (("genres", "genre"), ("themes", "theme"), ("franchises", "franchise")):
            filename = f"{endpoint}.xml"
            record_count = write_xml(staging / filename, endpoint, tag, iter_catalog(endpoint, headers))
            exports.append((filename, games_output.with_name(filename), record_count))
        exports.append(("games.xml", games_output, game_count))

        replaced = []
        try:
            for filename, output, _ in exports:
                backup = staging / f"previous-{filename}"
                if output != games_output and output.exists():
                    copy2(output, backup)
                (staging / filename).replace(output)
                replaced.append((output, backup))
        except OSError:
            for output, backup in reversed(replaced):
                if backup.exists():
                    backup.replace(output)
                else:
                    output.unlink()
            raise
    return [(output, record_count) for _, output, record_count in exports]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--query", help="Requête APICalypse IGDB (une seule requête)")
    parser.add_argument(
        "--output", type=Path, default=Path("thesaurus") / "games.xml",
        help="Fichier XML de sortie",
    )
    args = parser.parse_args()
    if args.query is None and any(
        args.output.resolve() == args.output.with_name(filename).resolve()
        for filename in ("characters.xml", "genres.xml", "themes.xml", "franchises.xml")
    ):
        parser.error(
            "--output doit être distinct de characters.xml, genres.xml, themes.xml et franchises.xml."
        )
    try:
        credentials = load_credentials()
        token = post_json(
            "https://id.twitch.tv/oauth2/token",
            urlencode({**credentials, "grant_type": "client_credentials"}).encode(),
            {"Content-Type": "application/x-www-form-urlencoded"},
        )["access_token"]
        headers = {
            "Client-ID": credentials["client_id"], "Authorization": f"Bearer {token}",
            "Content-Type": "text/plain", "Accept": "application/json",
        }
        if args.query is None:
            for output, record_count in write_default_exports(args.output, headers):
                print(f"{record_count} entrées enregistrées dans {output.resolve()}")
        else:
            count = write_xml(args.output, "games", "game", iter_games(args.query, headers))
            print(f"{count} jeux enregistrés dans {args.output.resolve()}")
    except HTTPError as error:
        # Ne pas afficher la requête, les en-têtes ou la réponse d'authentification.
        print(f"Erreur HTTP {error.code} lors de l'appel à {error.url.split('?')[0]}", file=sys.stderr)
        return 1
    except (URLError, OSError, ValueError, KeyError) as error:
        print(f"Échec de la requête ({type(error).__name__}). Vérifiez .env, le réseau et le chemin de sortie.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
