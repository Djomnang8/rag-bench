"""Chargement et validation du jeu d'evaluation.

Un jeu d'evaluation mal forme fausse toutes les mesures sans jamais lever
d'erreur : une question sans document attendu compterait comme un echec
systematique et ferait chuter le score d'une configuration qui, elle, va tres
bien. Le chargement est donc strict.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path


@dataclass(frozen=True)
class Question:
    identifiant: str
    question: str
    """Nom de fichier du document qui contient la reponse."""
    document: str
    """Termes qui doivent apparaitre dans le passage retrouve."""
    termes_attendus: list[str] = field(default_factory=list)
    reponse_attendue: str = ""


@dataclass(frozen=True)
class Jeu:
    nom: str
    description: str
    questions: list[Question]
    """Questions dont la reponse n'est nulle part dans le corpus."""
    hors_corpus: list[str]

    @property
    def taille(self) -> int:
        return len(self.questions)


class JeuInvalide(ValueError):
    """Levee quand le jeu d'evaluation ne peut pas servir de reference."""


def charger(chemin: str | Path) -> Jeu:
    donnees = json.loads(Path(chemin).read_text(encoding="utf-8-sig"))

    brutes = donnees.get("questions", [])
    if not brutes:
        raise JeuInvalide("Le jeu ne contient aucune question")

    questions: list[Question] = []
    identifiants: set[str] = set()

    for rang, brute in enumerate(brutes, start=1):
        identifiant = brute.get("id") or f"Q{rang:02d}"
        if identifiant in identifiants:
            raise JeuInvalide(f"Identifiant en double : {identifiant}")
        identifiants.add(identifiant)

        if not brute.get("question"):
            raise JeuInvalide(f"{identifiant} : question absente")
        if not brute.get("document"):
            raise JeuInvalide(f"{identifiant} : document attendu absent")

        questions.append(
            Question(
                identifiant=identifiant,
                question=brute["question"],
                document=brute["document"],
                termes_attendus=list(brute.get("termes_attendus", [])),
                reponse_attendue=brute.get("reponse_attendue", ""),
            )
        )

    return Jeu(
        nom=donnees.get("nom", "sans nom"),
        description=donnees.get("description", ""),
        questions=questions,
        hors_corpus=list(donnees.get("hors_corpus", [])),
    )
