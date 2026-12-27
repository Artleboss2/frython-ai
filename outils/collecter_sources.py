# -*- coding: utf-8 -*-
"""Télécharge les sources officielles pour construire la grande base.

Usage (depuis la racine du dépôt) :
    python outils/collecter_sources.py
    python outils/collecter_sources.py --dossier sources --frython-tag v3.5.1
    python outils/collecter_sources.py --frython-local CHEMIN --fryfri-local CHEMIN

Le script récupère les archives officielles (aucun compte, aucun token) :
  - https://github.com/Artleboss2/frython (tag v3.5.1 par défaut) ;
  - https://github.com/Artleboss2/fryfri (branche main).
Il les extrait dans sources/frython et sources/fryfri. Utilise uniquement la
bibliothèque standard Python (urllib + tarfile), donc fonctionne sur Colab
comme sur le PC, sans git ni pip.

Les options --frython-local et --fryfri-local copient un dossier déjà présent
sur le disque à la place du téléchargement (utile hors ligne).
"""
import argparse
import io
import shutil
import sys
import tarfile
import urllib.request
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent

FRYTHON_URL = "https://codeload.github.com/Artleboss2/frython/tar.gz/refs/tags/{tag}"
FRYFRI_URL = "https://codeload.github.com/Artleboss2/fryfri/tar.gz/refs/heads/main"
FRYTHON_TAG = "v3.5.1"


def extraire_archive(url, destination, nom):
    """Télécharge une archive .tar.gz et l'extrait dans destination."""
    if destination.exists():
        shutil.rmtree(destination)
    destination.mkdir(parents=True, exist_ok=True)
    print("Téléchargement :", url)
    requete = urllib.request.Request(url, headers={"User-Agent": "frython-ai/outils"})
    with urllib.request.urlopen(requete, timeout=120) as reponse:
        donnees = reponse.read()
    print("  archive reçue : %.1f Ko" % (len(donnees) / 1024.0))
    with tarfile.open(fileobj=io.BytesIO(donnees), mode="r:gz") as archive:
        membres = archive.getmembers()
        racine_archive = membres[0].name.split("/")[0] if membres else ""
        for membre in membres:
            # Sécurité : refuse les chemins hors du dossier de destination.
            chemin = (destination / membre.name).resolve()
            if destination.resolve() not in chemin.parents and chemin != destination.resolve():
                continue
            if membre.isdir():
                chemin.mkdir(parents=True, exist_ok=True)
            elif membre.isfile():
                chemin.parent.mkdir(parents=True, exist_ok=True)
                source = archive.extractfile(membre)
                if source is not None:
                    with open(chemin, "wb") as sortie:
                        shutil.copyfileobj(source, sortie)
    print("  %s extrait dans %s" % (nom, destination))
    return racine_archive


def copier_dossier(source, destination, nom):
    source = Path(source)
    if not source.is_absolute():
        source = (Path.cwd() / source).resolve()
    if not source.is_dir():
        raise SystemExit("Erreur : dossier introuvable : %s" % source)
    if destination.exists():
        shutil.rmtree(destination)
    shutil.copytree(source, destination, ignore=shutil.ignore_patterns(".git", "__pycache__", "target"))
    print("Copie locale : %s -> %s" % (nom, destination))


def main():
    parseur = argparse.ArgumentParser(description="Télécharge les sources officielles Frython et fryfri.")
    parseur.add_argument("--dossier", default=str(RACINE / "sources"), help="dossier de destination (défaut : sources/)")
    parseur.add_argument("--frython-tag", default=FRYTHON_TAG, help="tag du dépôt frython (défaut : v3.5.1)")
    parseur.add_argument("--frython-local", default="", help="dossier local à copier pour frython")
    parseur.add_argument("--fryfri-local", default="", help="dossier local à copier pour fryfri")
    parseur.add_argument("--sans-frython", action="store_true", help="ne pas récupérer frython")
    parseur.add_argument("--sans-fryfri", action="store_true", help="ne pas récupérer fryfri")
    arguments = parseur.parse_args()

    dossier = Path(arguments.dossier)
    if not dossier.is_absolute():
        dossier = (Path.cwd() / dossier).resolve()
    dossier.mkdir(parents=True, exist_ok=True)

    if not arguments.sans_frython:
        destination = dossier / "frython"
        if arguments.frython_local:
            copier_dossier(arguments.frython_local, destination, "frython")
        else:
            url = FRYTHON_URL.format(tag=arguments.frython_tag)
            extraire_archive(url, destination, "frython")
        attendu = destination / "documentation.md"
        if not attendu.exists():
            raise SystemExit("Erreur : %s introuvable après extraction" % attendu)

    if not arguments.sans_fryfri:
        destination = dossier / "fryfri"
        if arguments.fryfri_local:
            copier_dossier(arguments.fryfri_local, destination, "fryfri")
        else:
            extraire_archive(FRYFRI_URL, destination, "fryfri")
        attendu = destination / "README.md"
        if not attendu.exists():
            raise SystemExit("Erreur : %s introuvable après extraction" % attendu)

    tailles = []
    for nom in ["frython", "fryfri"]:
        chemin = dossier / nom
        if chemin.exists():
            total = sum(f.stat().st_size for f in chemin.rglob("*") if f.is_file())
            tailles.append("%s : %.0f Ko" % (nom, total / 1024.0))
    print("Sources prêtes dans", dossier, "(" + " | ".join(tailles) + ")")


if __name__ == "__main__":
    try:
        main()
    except Exception as erreur:  # message clair sans tracePython pour l'utilisateur
        print("Erreur :", erreur, file=sys.stderr)
        sys.exit(1)
