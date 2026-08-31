#!/usr/bin/env python3
"""
calibrer-seuil.py — Trouve le seuil de refus du systeme de reference, et montre
ce qu'il coute.

POURQUOI CET OUTIL
------------------
Un seuil de refus est un nombre magique. Ecrire `SEUIL_REFUS = 2.2` dans le code
sans pouvoir dire d'ou il vient, c'est le rendre indefendable : personne ne sait
s'il est bon, ni ce qu'il faudrait changer pour l'ameliorer.

Ce script balaie les seuils possibles et mesure, pour chacun, les deux choses
qui s'opposent :

  * le REFUS CORRECT   — part des questions hors corpus auxquelles le systeme
                          se tait, comme il le devrait ;
  * le SILENCE A TORT  — part des vraies questions auxquelles il se tait alors
                          qu'il avait la reponse.

Ces deux mesures tirent en sens inverse. Monter le seuil ameliore la premiere et
degrade la seconde. Il n'existe pas de « bon » seuil dans l'absolu : il existe un
arbitrage, et ce sont les consequences metier qui tranchent.

Usage :
    python outils/calibrer-seuil.py
    python outils/calibrer-seuil.py --md      table Markdown pour le README
"""

from __future__ import annotations

import json
import os
import sys

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RACINE)

from rag_bench.client import Configuration  # noqa: E402
from rag_bench.reference import SystemeReference  # noqa: E402

SEUILS = [0.0, 0.5, 1.0, 1.5, 2.0, 2.2, 2.5, 3.0, 3.5, 4.0, 5.0, 6.0, 8.0]


def mesurer(systeme, jeu, seuil):
    cfg = Configuration(nom=f"seuil {seuil}", canal="lexical", seuil=seuil)

    # Hors corpus : le systeme DOIT se taire.
    refus_corrects = sum(
        1 for q in jeu["hors_corpus"] if systeme.demander(q, cfg).hors_corpus
    )

    # Vraies questions : le systeme NE DOIT PAS se taire, et doit trouver le
    # bon document.
    silences_a_tort = 0
    bons_documents = 0
    for q in jeu["questions"]:
        r = systeme.demander(q["question"], cfg)
        if r.hors_corpus:
            silences_a_tort += 1
        elif r.citations and r.citations[0].document == q["document"]:
            bons_documents += 1

    n_hors = len(jeu["hors_corpus"])
    n_vraies = len(jeu["questions"])
    return {
        "seuil": seuil,
        "refus_corrects": refus_corrects,
        "taux_refus": refus_corrects / n_hors * 100,
        "silences_a_tort": silences_a_tort,
        "taux_silence_a_tort": silences_a_tort / n_vraies * 100,
        "bons_documents": bons_documents,
        "taux_bon_document": bons_documents / n_vraies * 100,
    }


def principal():
    markdown = "--md" in sys.argv
    systeme = SystemeReference()
    jeu = json.load(open(os.path.join(RACINE, "jeux", "evaluation-docurag.json"),
                         encoding="utf-8"))

    lignes = [mesurer(systeme, jeu, s) for s in SEUILS]

    # Le meilleur compromis : on maximise (refus corrects + bons documents),
    # ce qui revient a compter les bonnes decisions sur l'ensemble du jeu.
    for l in lignes:
        l["bonnes_decisions"] = l["refus_corrects"] + l["bons_documents"]
    meilleur = max(lignes, key=lambda l: (l["bonnes_decisions"], -l["seuil"]))

    n_hors = len(jeu["hors_corpus"])
    n_vraies = len(jeu["questions"])
    total = n_hors + n_vraies

    if markdown:
        print("| Seuil | Refus corrects | Silences à tort | Bon document | Bonnes décisions |")
        print("| ---: | ---: | ---: | ---: | ---: |")
        for l in lignes:
            marque = " **←**" if l is meilleur else ""
            print(f"| {l['seuil']:.1f} | {l['refus_corrects']}/{n_hors} "
                  f"({l['taux_refus']:.0f} %) | {l['silences_a_tort']}/{n_vraies} "
                  f"({l['taux_silence_a_tort']:.0f} %) | {l['bons_documents']}/{n_vraies} "
                  f"({l['taux_bon_document']:.0f} %) | "
                  f"**{l['bonnes_decisions']}/{total}**{marque} |")
        return 0

    print("Calibrage du seuil de refus — systeme de reference BM25")
    print(f"Jeu : {n_vraies} questions du corpus, {n_hors} hors corpus\n")
    print(f"{'seuil':>6} {'refus corrects':>16} {'silences a tort':>17} "
          f"{'bon document':>14} {'bonnes decisions':>18}")
    print("-" * 78)
    for l in lignes:
        marque = "  <--" if l is meilleur else ""
        print(f"{l['seuil']:6.1f} {l['refus_corrects']:>7}/{n_hors} ({l['taux_refus']:3.0f} %) "
              f"{l['silences_a_tort']:>8}/{n_vraies} ({l['taux_silence_a_tort']:3.0f} %) "
              f"{l['bons_documents']:>5}/{n_vraies} ({l['taux_bon_document']:3.0f} %) "
              f"{l['bonnes_decisions']:>10}/{total}{marque}")
    print("-" * 78)
    print(f"\nMeilleur compromis : seuil {meilleur['seuil']:.1f} — "
          f"{meilleur['bonnes_decisions']}/{total} bonnes decisions")
    print()
    print("Lecture : il n'existe pas de bon seuil dans l'absolu. Monter le seuil")
    print("ameliore le refus des questions hors corpus et degrade le rappel sur les")
    print("vraies questions. Le choix depend de ce qui coute le plus cher : une")
    print("reponse inventee, ou une question restee sans reponse.")
    return 0


if __name__ == "__main__":
    sys.exit(principal())
