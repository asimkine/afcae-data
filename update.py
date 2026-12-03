#!/usr/bin/env python3
"""Télécharge la liste des films publiée chaque nuit par l'AFCAE et la convertit en JSON.

Usage :
    python update.py [--xls fichier_local.xls] [--out afcae.json]

Sans --xls, le lien du fichier du jour est lu sur https://www.art-et-essai.org/films.
Le JSON est déterministe (aucun horodatage) : il ne change que si les données changent,
ce qui évite des commits inutiles et permet à l'app de s'appuyer sur l'ETag.
"""

import argparse
import datetime
import json
import os
import re
import sys
import urllib.request

import xlrd

FILMS_PAGE = "https://www.art-et-essai.org/films"
XLS_LINK = re.compile(r'https://www\.art-et-essai\.org/storage/AFCAE-liste-films-\d{8}\.xls')
USER_AGENT = "Mozilla/5.0 (compatible; afcae-data/1.0; +https://github.com/asimkine/afcae-data)"

MOIS = {
    "janvier": 1, "fevrier": 2, "février": 2, "mars": 3, "avril": 4, "mai": 5, "juin": 6,
    "juillet": 7, "aout": 8, "août": 8, "septembre": 9, "octobre": 10, "novembre": 11,
    "decembre": 12, "décembre": 12,
}

# En-têtes attendus dans le fichier AFCAE → clés du JSON
COLUMNS = {
    "Titre": "titre",
    "Statut": "statut",
    "Cinéaste(s)": "cineaste",
    "Année de production": "annee",
    "Date de sortie": "sortie",
    "Date de ressortie": "ressortie",
    "Visa": "visa",
    "Label(s)": "labels",
    "Soutien(s) AFCAE": "soutiens",
}


def fetch(url: str) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=60) as resp:
        return resp.read()


def find_xls_url() -> str:
    html = fetch(FILMS_PAGE).decode("utf-8", errors="replace")
    links = sorted(set(XLS_LINK.findall(html)))
    if not links:
        sys.exit("Lien vers le fichier AFCAE introuvable sur la page /films")
    return links[-1]  # le plus récent (date dans le nom)


def text(value) -> str:
    if isinstance(value, float):
        return str(int(value)) if value.is_integer() else str(value)
    return str(value).strip()


def cnc_date(value, datemode: int) -> str:
    """Convertit « 01 novembre 2022 » (ou une date Excel) en « 01/11/2022 »."""
    if isinstance(value, float) and value > 0:
        d = xlrd.xldate.xldate_as_datetime(value, datemode)
        return d.strftime("%d/%m/%Y")
    m = re.fullmatch(r"(\d{1,2})\s+(\S+)\s+(\d{4})", text(value).lower())
    if not m or m.group(2) not in MOIS:
        return ""
    try:
        d = datetime.date(int(m.group(3)), MOIS[m.group(2)], int(m.group(1)))
    except ValueError:
        return ""
    return d.strftime("%d/%m/%Y")


def split_list(value) -> list[str]:
    return [part.strip() for part in text(value).split(",") if part.strip()]


def convert(xls: bytes) -> list[dict]:
    # Le fichier exporté par le site a une structure OLE légèrement non conforme
    book = xlrd.open_workbook(file_contents=xls, ignore_workbook_corruption=True,
                              logfile=open(os.devnull, "w"))
    sheet = book.sheet_by_index(0)
    header = [text(c) for c in sheet.row_values(0)]
    missing = [name for name in COLUMNS if name not in header]
    if missing:
        sys.exit(f"Colonnes absentes du fichier AFCAE : {missing}")
    idx = {key: header.index(name) for name, key in COLUMNS.items()}

    films = []
    for r in range(1, sheet.nrows):
        row = sheet.row_values(r)
        titre = text(row[idx["titre"]])
        if not titre:
            continue
        film = {
            "titre": titre,
            "statut": text(row[idx["statut"]]),
            "cineaste": text(row[idx["cineaste"]]),
            "visa": re.sub(r"\D", "", text(row[idx["visa"]])),
            "annee": text(row[idx["annee"]]),
            "sortie": cnc_date(row[idx["sortie"]], book.datemode),
            "ressortie": cnc_date(row[idx["ressortie"]], book.datemode),
            "labels": split_list(row[idx["labels"]]),
            "soutiens": split_list(row[idx["soutiens"]]),
        }
        # Champs vides omis pour alléger le fichier
        films.append({k: v for k, v in film.items() if v})

    films.sort(key=lambda f: (f.get("visa", ""), f["titre"]))
    return films


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--xls", help="fichier .xls local (sinon téléchargé)")
    parser.add_argument("--out", default="afcae.json")
    args = parser.parse_args()

    if args.xls:
        with open(args.xls, "rb") as f:
            xls = f.read()
    else:
        url = find_xls_url()
        print(f"Téléchargement de {url}")
        xls = fetch(url)

    films = convert(xls)
    if len(films) < 1000:
        sys.exit(f"Seulement {len(films)} films : fichier suspect, rien n'est écrit")

    with open(args.out, "w", encoding="utf-8") as f:
        json.dump({"films": films}, f, ensure_ascii=False, separators=(",", ":"))
        f.write("\n")
    print(f"{len(films)} films écrits dans {args.out}")


if __name__ == "__main__":
    main()
