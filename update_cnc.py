#!/usr/bin/env python3
"""Convertit la liste open data des visas CNC (data.gouv.fr) en JSON compact.

Usage :
    python update_cnc.py [--csv fichier_local.csv] [--out cnc_visas.json]

Le jeu de données est mis à jour une fois par an par le CNC (« de 1945 à AAAA ») ;
son titre change mais son identifiant reste stable. Sans --csv, la ressource CSV la plus
récente est retrouvée via l'API data.gouv.fr.

Format de sortie (déterministe, aucun horodatage) :
    {"edition": "<titre du jeu de données>",
     "films": [[visa, titre, réalisation, année, format, décision], …]}
format : "L" long-métrage, "C" court-métrage, "" non renseigné.
"""

import argparse
import csv
import io
import json
import sys
import urllib.request

DATASET_ID = "6311c164ebfb165ddc828ded"
DATASET_API = f"https://www.data.gouv.fr/api/1/datasets/{DATASET_ID}/"
USER_AGENT = "afcae-data/1.0 (+https://github.com/asimkine/afcae-data)"
MISSING = "non renseigné"


def fetch(url: str) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=120) as resp:
        return resp.read()


def latest_csv() -> tuple[str, str]:
    """Renvoie (titre du jeu de données, URL du CSV le plus récent)."""
    dataset = json.loads(fetch(DATASET_API))
    csvs = [r for r in dataset["resources"] if (r.get("format") or "").lower() == "csv"]
    if not csvs:
        sys.exit("Aucune ressource CSV dans le jeu de données")
    csvs.sort(key=lambda r: r.get("last_modified") or "", reverse=True)
    return dataset["title"], csvs[0]["url"]


def clean(value: str) -> str:
    value = " ".join((value or "").split())
    return "" if value.lower() == MISSING else value


def format_code(value: str) -> str:
    v = clean(value).lower()
    if v.startswith("long"):
        return "L"
    if v.startswith("court"):
        return "C"
    return ""


def convert(raw: bytes) -> list[list[str]]:
    text = raw.decode("utf-8-sig")
    reader = csv.DictReader(io.StringIO(text), delimiter=";")
    expected = {"Titre", "Réalisation", "Format", "Date", "N° de visa", "Décision"}
    missing = expected - set(reader.fieldnames or [])
    if missing:
        sys.exit(f"Colonnes absentes du CSV : {sorted(missing)}")

    films = []
    for row in reader:
        visa = "".join(ch for ch in row["N° de visa"] if ch.isdigit())
        titre = clean(row["Titre"])
        if not visa or not titre:
            continue
        films.append([
            visa,
            titre,
            clean(row["Réalisation"]),
            clean(row["Date"]),
            format_code(row["Format"]),
            clean(row["Décision"]),
        ])
    films.sort(key=lambda f: (int(f[0]), f[1]))
    return films


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--csv", help="fichier CSV local (sinon téléchargé)")
    parser.add_argument("--edition", help="titre de l'édition si --csv est utilisé")
    parser.add_argument("--out", default="cnc_visas.json")
    args = parser.parse_args()

    if args.csv:
        edition = args.edition or "Liste des visas d'exploitations cinématographiques"
        with open(args.csv, "rb") as f:
            raw = f.read()
    else:
        edition, url = latest_csv()
        print(f"{edition}\nTéléchargement de {url}")
        raw = fetch(url)

    films = convert(raw)
    if len(films) < 50000:
        sys.exit(f"Seulement {len(films)} films : fichier suspect, rien n'est écrit")

    with open(args.out, "w", encoding="utf-8") as f:
        json.dump({"edition": edition, "films": films}, f, ensure_ascii=False, separators=(",", ":"))
        f.write("\n")
    print(f"{len(films)} films écrits dans {args.out}")


if __name__ == "__main__":
    main()
