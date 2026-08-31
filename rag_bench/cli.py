"""Interface en ligne de commande.

    rag-bench --jeu jeux/evaluation-docurag.json
    rag-bench --html rapport.html --json resultats.json
    rag-bench --minimum-mrr 0.80
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from rag_bench import rapport
from rag_bench.client import ApiIndisponible, ClientDocuRag
from rag_bench.experience import GRILLE_PAR_DEFAUT, campagne
from rag_bench.jeu import JeuInvalide, charger

VERSION = "1.0.0"


def construire_analyseur() -> argparse.ArgumentParser:
    analyseur = argparse.ArgumentParser(
        prog="rag-bench",
        description=(
            "Mesure la qualite d'un systeme RAG : recuperation, ancrage des reponses, "
            "refus hors corpus et latence, sur plusieurs configurations."
        ),
    )
    analyseur.add_argument(
        "--jeu",
        default="jeux/evaluation-docurag.json",
        help="Jeu d'evaluation au format JSON",
    )
    analyseur.add_argument(
        "--api", default="http://localhost:8300", help="URL de l'API DocuRAG"
    )
    analyseur.add_argument(
        "--reference",
        action="store_true",
        help=(
            "Evalue le systeme de reference local (BM25, bibliotheque standard) "
            "au lieu de DocuRAG. Ne demande aucune installation : c'est ce qui rend "
            "les chiffres publies reproductibles par n'importe qui."
        ),
    )
    analyseur.add_argument("--json", metavar="FICHIER", help="Ecrit les resultats en JSON")
    analyseur.add_argument("--html", metavar="FICHIER", help="Ecrit un rapport HTML autonome")
    analyseur.add_argument(
        "--minimum-mrr",
        type=float,
        default=None,
        metavar="VALEUR",
        help="Code de sortie 1 si la meilleure configuration passe sous ce MRR",
    )
    analyseur.add_argument("--silencieux", action="store_true", help="N'affiche que le tableau")
    analyseur.add_argument("--sans-couleur", action="store_true", help="Desactive les couleurs")
    analyseur.add_argument("--version", action="version", version=f"rag-bench {VERSION}")
    return analyseur


def main(arguments: list[str] | None = None) -> int:
    options = construire_analyseur().parse_args(arguments)

    try:
        jeu = charger(options.jeu)
    except (FileNotFoundError, JeuInvalide) as erreur:
        print(f"Jeu d'evaluation inutilisable : {erreur}", file=sys.stderr)
        return 2

    if options.reference:
        # Le systeme de reference tourne en local, sans rien installer. C'est ce
        # qui permet a n'importe qui de reproduire les chiffres publies.
        from rag_bench.reference import GRILLE_REFERENCE, SystemeReference

        client = SystemeReference()
        sante = client.sante()
        # Grille dediee : un systeme lexical ne peut pas faire varier le canal.
        # Lui appliquer la grille de DocuRAG produirait six lignes identiques
        # presentees comme une comparaison.
        grille = GRILLE_REFERENCE
    else:
        grille = GRILLE_PAR_DEFAUT
        client = ClientDocuRag(options.api)
        try:
            sante = client.sante()
        except ApiIndisponible as erreur:
            print(
                f"{erreur}\nLancez DocuRAG : cd serveur && npm run dev\n"
                f"Ou evaluez la reference locale, sans rien installer : "
                f"python -m rag_bench --reference",
                file=sys.stderr,
            )
            return 2

    total = (len(jeu.questions) + len(jeu.hors_corpus)) * len(grille)
    if not options.silencieux:
        print(f"Jeu     : {jeu.nom} — {jeu.taille} questions, {len(jeu.hors_corpus)} hors corpus")
        if options.reference:
            print(f"Systeme : reference locale BM25 — {sante.get('passages')} passages, "
                  f"{sante.get('documents')} documents, aucune dependance")
        else:
            print(f"Systeme : {options.api} — {sante.get('passagesIndexes')} passages, "
                  f"stockage {sante.get('stockage')}, generation {sante.get('fournisseur')}")
        print(f"Campagne: {len(grille)} configurations, {total} appels\n")

    avancement = {"fait": 0}

    def progresser(_identifiant: str) -> None:
        avancement["fait"] += 1
        if not options.silencieux:
            print(f"\r  {avancement['fait']}/{total} appels", end="", flush=True)

    try:
        resultats = campagne(client, jeu, grille=grille, sur_progression=progresser)
    except ApiIndisponible as erreur:
        print(f"\n{erreur}", file=sys.stderr)
        return 2

    if not options.silencieux:
        print("\r" + " " * 30 + "\r", end="")

    print(rapport.en_console(resultats, actives=False if options.sans_couleur else None))

    if options.json:
        Path(options.json).write_text(rapport.en_json(resultats), encoding="utf-8")
        print(f"  Resultats JSON : {options.json}")

    if options.html:
        Path(options.html).write_text(rapport.en_html(resultats, jeu.nom), encoding="utf-8")
        print(f"  Rapport HTML   : {options.html}")

    if options.minimum_mrr is not None:
        meilleur = max(resultat.agregat.mrr for resultat in resultats)
        if meilleur < options.minimum_mrr:
            print(
                f"\nMRR de {meilleur:.3f} sous le minimum exige de {options.minimum_mrr:.3f}",
                file=sys.stderr,
            )
            return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
