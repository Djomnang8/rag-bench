"""Un jeu d'évaluation mal formé fausse toutes les mesures : il doit être refusé."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from rag_bench.jeu import JeuInvalide, charger

RACINE = Path(__file__).resolve().parent.parent


def ecrire(dossier: Path, contenu: dict) -> Path:
    chemin = dossier / "jeu.json"
    chemin.write_text(json.dumps(contenu, ensure_ascii=False), encoding="utf-8")
    return chemin


def test_jeu_livre_avec_le_projet_est_valide():
    jeu = charger(RACINE / "jeux" / "evaluation-docurag.json")
    assert jeu.taille >= 20
    assert len(jeu.hors_corpus) >= 5
    for question in jeu.questions:
        assert question.document.endswith(".md")
        assert question.termes_attendus


def test_chargement_minimal(tmp_path):
    chemin = ecrire(
        tmp_path,
        {"questions": [{"id": "Q1", "question": "Une question ?", "document": "a.md"}]},
    )
    jeu = charger(chemin)
    assert jeu.taille == 1
    assert jeu.questions[0].identifiant == "Q1"
    assert jeu.questions[0].termes_attendus == []


def test_jeu_vide_refuse(tmp_path):
    with pytest.raises(JeuInvalide, match="aucune question"):
        charger(ecrire(tmp_path, {"questions": []}))


def test_question_sans_document_refusee(tmp_path):
    with pytest.raises(JeuInvalide, match="document attendu absent"):
        charger(ecrire(tmp_path, {"questions": [{"id": "Q1", "question": "Une question ?"}]}))


def test_question_sans_libelle_refusee(tmp_path):
    with pytest.raises(JeuInvalide, match="question absente"):
        charger(ecrire(tmp_path, {"questions": [{"id": "Q1", "document": "a.md"}]}))


def test_identifiant_en_double_refuse(tmp_path):
    contenu = {
        "questions": [
            {"id": "Q1", "question": "Première ?", "document": "a.md"},
            {"id": "Q1", "question": "Seconde ?", "document": "b.md"},
        ]
    }
    with pytest.raises(JeuInvalide, match="double"):
        charger(ecrire(tmp_path, contenu))


def test_identifiant_attribue_par_defaut(tmp_path):
    chemin = ecrire(tmp_path, {"questions": [{"question": "Une question ?", "document": "a.md"}]})
    assert charger(chemin).questions[0].identifiant == "Q01"


def test_fichier_avec_bom(tmp_path):
    chemin = tmp_path / "jeu.json"
    contenu = {"questions": [{"id": "Q1", "question": "Une question ?", "document": "a.md"}]}
    chemin.write_bytes(("﻿" + json.dumps(contenu)).encode("utf-8"))
    assert charger(chemin).taille == 1
