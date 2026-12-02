$ErrorActionPreference = 'Stop'
$scratch = Join-Path ([System.IO.Path]::GetTempPath()) ('rmlmapper-' + [guid]::NewGuid())
New-Item -ItemType Directory -Path $scratch | Out-Null
Push-Location -LiteralPath $PSScriptRoot

try {
    # Prepare reduced sources and resolve the costly joins before running RMLMapper.
    @'
import json
import re
import sys
from collections import defaultdict
from pathlib import Path
from xml.etree import ElementTree as ET

scratch = Path(sys.argv[1])
sources = Path("thesaurus")
igdb = (sources / "igdb-mapping.rml.ttl").read_text(encoding="utf-8")
tmdb = (sources / "tmdb-mapping.rml.ttl").read_text(encoding="utf-8")

def use_template(mapping, parent, child, template):
    pattern = (
        rf'rr:parentTriplesMap <http://example.org/mapping/{re.escape(parent)}>\s*;'
        rf'\s*rr:joinCondition \[\s*rr:child "{re.escape(child)}"\s*;\s*rr:parent "[^"]+"\s*\]'
    )
    updated, count = re.subn(pattern, f'rr:template "{template}" ; rr:termType rr:IRI', mapping)
    if count != 1:
        raise ValueError(f"Expected one join for {parent} and {child}, found {count}")
    return updated

franchises = ET.parse(sources / "franchises.xml").getroot()
franchises_by_name = defaultdict(list)
for franchise in franchises.findall("franchise"):
    name, identifier = franchise.findtext("name"), franchise.findtext("id")
    if name and identifier:
        franchises_by_name[name].append(identifier)

movies = json.loads((sources / "movie.json").read_text(encoding="utf-8"))
for movie in movies.values() if isinstance(movies, dict) else movies:
    collection = movie.get("belongs_to_collection")
    if collection:
        movie["matching_franchise_ids"] = franchises_by_name.get(collection.get("name"), [])
(scratch / "movie.json").write_text(json.dumps(movies, ensure_ascii=False), encoding="utf-8")

tmdb = tmdb.replace('"thesaurus/movie.json"', '"/scratch/movie.json"')
tmdb = use_template(tmdb, "igdb#Franchise", "$.belongs_to_collection.name",
                    "http://example.org/data/igdb/franchise/{$.matching_franchise_ids.*}")
tmdb = use_template(tmdb, "tmdb#TMDBMovieCollection", "$.belongs_to_collection.id",
                    "http://example.org/data/tmdb/collection/{$.belongs_to_collection.id}")
(scratch / "tmdb.rml.ttl").write_text(tmdb, encoding="utf-8")

igdb = igdb.replace('"thesaurus/games.xml"', '"/scratch/games.xml"')
igdb = use_template(igdb, "igdb#Keyword", "keywords/item/id",
                    "http://example.org/data/igdb/keyword/{keywords/item/id}")
igdb = use_template(igdb, "igdb#Character", "id",
                    "http://example.org/data/igdb/character/{id}")

references = []
for parent, source, tag, ref in [
    ("IGDBTheme", "themes.xml", "theme", "themes/item"),
    ("IGDBGenre", "genres.xml", "genre", "genres/item"),
    ("Franchise", "franchises.xml", "franchise", "franchise/id"),
    ("Franchise", "franchises.xml", "franchise", "franchises/item"),
]:
    records = ET.parse(sources / source).getroot().findall(tag)
    valid_ids = {record.findtext("id") for record in records}
    field = "matched_" + ref.replace("/", "_")
    references.append((ref, field, valid_ids))
    igdb = use_template(igdb, f"igdb#{parent}", ref,
                        f"http://example.org/data/igdb/{tag}/{{{field}}}")

fields = {"id", "name", "themes", "genres", "franchise", "franchises", "keywords"}
events = iter(ET.iterparse(sources / "games.xml", events=("start", "end")))
_, root = next(events)
depth = 1
with (scratch / "games.xml").open("wb") as target:
    target.write(b'<?xml version="1.0" encoding="utf-8"?>\n<games>\n')
    for event, game in events:
        if event == "start":
            depth += 1
            continue
        depth -= 1
        if depth != 1 or game.tag != "game":
            continue
        for child in list(game):
            if child.tag not in fields:
                game.remove(child)
            elif child.tag == "franchise":
                for element in list(child):
                    if element.tag != "id":
                        child.remove(element)
            elif child.tag == "keywords":
                for item in child.findall("item"):
                    for element in list(item):
                        if element.tag not in {"id", "name"}:
                            item.remove(element)
        for ref, field, valid_ids in references:
            for element in game.findall(ref):
                identifier = "".join(element.itertext())
                if identifier in valid_ids:
                    ET.SubElement(game, field).text = identifier
        target.write(ET.tostring(game, encoding="utf-8"))
        root.remove(game)
    target.write(b"</games>\n")
(scratch / "igdb.rml.ttl").write_text(igdb, encoding="utf-8")
'@ | python - $scratch
    if ($LASTEXITCODE -ne 0) { throw 'Echec de la preparation des donnees.' }

    docker run --rm -e JAVA_TOOL_OPTIONS=-Xmx6g -v ".:/data" -v "${scratch}:/scratch" -w /data `
        rmlio/rmlmapper-java:latest --mappingfile /scratch/tmdb.rml.ttl /scratch/igdb.rml.ttl `
        --outputfile /scratch/data.ttl --serialization turtle
    if ($LASTEXITCODE -ne 0) { throw "RMLMapper a echoue (code $LASTEXITCODE)." }

    $result = Get-Item -LiteralPath (Join-Path $scratch 'data.ttl')
    if ($result.Length -eq 0) { throw 'Le fichier Turtle est vide.' }
    $output = Join-Path $PSScriptRoot 'data.ttl'
    Move-Item -LiteralPath $result.FullName -Destination $output -Force
    Write-Output "Fichier genere : $output"
}
finally {
    Pop-Location
    foreach ($filename in 'movie.json', 'games.xml', 'tmdb.rml.ttl', 'igdb.rml.ttl', 'data.ttl') {
        $file = Join-Path $scratch $filename
        if (Test-Path -LiteralPath $file) { Remove-Item -LiteralPath $file }
    }
    [System.IO.Directory]::Delete($scratch)
}
