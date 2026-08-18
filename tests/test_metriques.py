"""Les métriques doivent être vérifiables à la main : c'est leur seule garantie."""

from __future__ import annotations

import pytest

from rag_bench import metriques


def test_normalisation_retire_les_accents():
    assert metriques.normaliser("Échéance  RÉGLÉE") == "echeance reglee"


@pytest.mark.parametrize(
    ("documents", "attendu", "rang"),
    [
        (["a.md", "b.md"], "a.md", 1),
        (["b.md", "a.md"], "a.md", 2),
        (["b.md", "c.md"], "a.md", None),
        ([], "a.md", None),
    ],
)
def test_rang_du_bon_document(documents, attendu, rang):
    assert metriques.rang_du_bon_document(documents, attendu) == rang


def test_rang_du_bon_passage_ignore_le_bon_document_sans_la_reponse():
    # Le premier passage vient du bon document mais ne porte pas l'information :
    # le transmettre seul à la génération ne permettrait pas de répondre.
    documents = ["contrat.md", "contrat.md"]
    passages = ["Objet et périmètre du contrat.", "Le cumul est plafonné à 15 %."]
    rang = metriques.rang_du_bon_passage(documents, passages, "contrat.md", ["15", "plafonn"])
    assert rang == 2


def test_rang_du_bon_passage_absent():
    documents = ["conges.md"]
    passages = ["Le télétravail est limité à trois jours."]
    assert metriques.rang_du_bon_passage(documents, passages, "contrat.md", ["15"]) is None


def test_recall_at_k():
    assert metriques.recall_at_k(1, 1) == 1.0
    assert metriques.recall_at_k(2, 1) == 0.0
    assert metriques.recall_at_k(3, 3) == 1.0
    assert metriques.recall_at_k(None, 5) == 0.0


def test_reciproque():
    assert metriques.reciproque(1) == 1.0
    assert metriques.reciproque(2) == 0.5
    assert metriques.reciproque(None) == 0.0


def test_couverture_termes():
    assert metriques.couverture_termes("Le plafond est de 15 %", ["15", "plafond"]) == 1.0
    assert metriques.couverture_termes("Le plafond est de 15 %", ["15", "absent"]) == 0.5
    assert metriques.couverture_termes("texte", []) == 1.0


def test_couverture_insensible_aux_accents():
    assert metriques.couverture_termes("échéance", ["echeance"]) == 1.0


def test_ancrage_complet_quand_la_reponse_sort_des_passages():
    passages = ["Le cumul des pénalités est plafonné à 15 % de la redevance mensuelle."]
    reponse = "Le cumul des pénalités est plafonné à 15 % de la redevance mensuelle."
    assert metriques.ancrage(reponse, passages) == 1.0


def test_ancrage_nul_quand_la_reponse_est_inventee():
    passages = ["Le cumul des pénalités est plafonné à 15 % de la redevance mensuelle."]
    reponse = "Les congés payés sont de trente jours ouvrables par an dans cette société."
    assert metriques.ancrage(reponse, passages) == 0.0


def test_ancrage_partiel():
    passages = ["Le cumul des pénalités est plafonné à 15 % de la redevance mensuelle."]
    reponse = (
        "Le cumul des pénalités est plafonné à 15 % de la redevance mensuelle. "
        "Cette phrase n'existe nulle part dans les passages et doit faire chuter le score."
    )
    valeur = metriques.ancrage(reponse, passages)
    assert 0.0 < valeur < 1.0


def test_ancrage_sans_passage_est_nul():
    assert metriques.ancrage("Une réponse quelconque.", []) == 0.0


def test_ancrage_reponse_vide():
    assert metriques.ancrage("   ", ["un passage"]) == 0.0


def test_moyenne_et_centile():
    assert metriques.moyenne([1.0, 2.0, 3.0]) == 2.0
    assert metriques.moyenne([]) == 0.0
    assert metriques.centile([10, 20, 30, 40], 0.5) == 30
    assert metriques.centile([], 0.9) == 0.0
