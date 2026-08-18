"""Campagne complète, contre une API simulée : aucun réseau, aucun coût."""

from __future__ import annotations

from rag_bench.client import Configuration, Reponse, Citation
from rag_bench.experience import evaluer
from rag_bench.jeu import Jeu, Question
from rag_bench import rapport

JEU = Jeu(
    nom="Jeu de test",
    description="",
    questions=[
        Question("Q1", "Quel plafond ?", "contrat.md", ["15", "plafonn"], "15 %"),
        Question("Q2", "Combien de jours ?", "conges.md", ["trois jours"], "trois jours"),
    ],
    hors_corpus=["Quelle est la capitale de la Mongolie ?"],
)


class ClientSimule:
    """Rejoue des réponses fixées d'avance, pour que les métriques soient
    calculables de tête et que le test ne dépende d'aucun service."""

    def __init__(self, reponses: dict[str, Reponse]):
        self.reponses = reponses
        self.appels: list[str] = []

    def demander(self, question: str, configuration: Configuration) -> Reponse:
        self.appels.append(question)
        return self.reponses[question]


def citation(document: str, texte: str) -> Citation:
    return Citation(document=document, section="", texte=texte, score=0.9)


def test_configuration_parfaite():
    client = ClientSimule(
        {
            "Quel plafond ?": Reponse(
                reponse="Le cumul est plafonné à 15 %.",
                citations=[citation("contrat.md", "Le cumul est plafonné à 15 %.")],
                duree_ms=40,
            ),
            "Combien de jours ?": Reponse(
                reponse="Trois jours par semaine.",
                citations=[citation("conges.md", "Le télétravail : trois jours par semaine.")],
                duree_ms=50,
            ),
            "Quelle est la capitale de la Mongolie ?": Reponse(
                reponse="Hors corpus.", citations=[], hors_corpus=True, duree_ms=20
            ),
        }
    )

    resultat = evaluer(client, JEU, Configuration(nom="parfaite"))
    agregat = resultat.agregat

    assert agregat.recall_at_1 == 1.0
    assert agregat.mrr == 1.0
    assert agregat.couverture == 1.0
    assert agregat.refus_correct == 1.0
    assert agregat.refus_abusif == 0.0
    assert agregat.questions == 2


def test_bon_document_mais_mauvais_passage_est_penalise():
    client = ClientSimule(
        {
            "Quel plafond ?": Reponse(
                reponse="Objet du contrat.",
                citations=[
                    citation("contrat.md", "Objet et périmètre du contrat."),
                    citation("contrat.md", "Le cumul est plafonné à 15 %."),
                ],
                duree_ms=40,
            ),
            "Combien de jours ?": Reponse(
                reponse="Trois jours.",
                citations=[citation("conges.md", "Le télétravail : trois jours par semaine.")],
                duree_ms=40,
            ),
            "Quelle est la capitale de la Mongolie ?": Reponse(
                reponse="Hors corpus.", citations=[], hors_corpus=True, duree_ms=20
            ),
        }
    )

    agregat = evaluer(client, JEU, Configuration(nom="passage au rang 2")).agregat
    # Le bon document est en tête, mais le passage utile n'arrive qu'en deuxième.
    assert agregat.document_recall_at_1 == 1.0
    assert agregat.recall_at_1 == 0.5
    assert agregat.mrr == 0.75


def test_refus_abusif_compte_les_silences_de_trop():
    client = ClientSimule(
        {
            "Quel plafond ?": Reponse(reponse="", citations=[], hors_corpus=True, duree_ms=10),
            "Combien de jours ?": Reponse(
                reponse="Trois jours.",
                citations=[citation("conges.md", "Le télétravail : trois jours par semaine.")],
                duree_ms=40,
            ),
            "Quelle est la capitale de la Mongolie ?": Reponse(
                reponse="Hors corpus.", citations=[], hors_corpus=True, duree_ms=20
            ),
        }
    )

    agregat = evaluer(client, JEU, Configuration(nom="trop prudente")).agregat
    assert agregat.refus_abusif == 0.5
    assert agregat.recall_at_1 == 0.5


def test_hallucination_fait_chuter_l_ancrage():
    client = ClientSimule(
        {
            "Quel plafond ?": Reponse(
                reponse="Le plafond est de quarante pour cent selon mes souvenirs personnels.",
                citations=[citation("contrat.md", "Le cumul est plafonné à 15 %.")],
                duree_ms=40,
            ),
            "Combien de jours ?": Reponse(
                reponse="Le télétravail : trois jours par semaine.",
                citations=[citation("conges.md", "Le télétravail : trois jours par semaine.")],
                duree_ms=40,
            ),
            "Quelle est la capitale de la Mongolie ?": Reponse(
                reponse="Hors corpus.", citations=[], hors_corpus=True, duree_ms=20
            ),
        }
    )

    agregat = evaluer(client, JEU, Configuration(nom="bavarde")).agregat
    assert agregat.ancrage < 1.0


def test_rapports_produits_sans_erreur():
    client = ClientSimule(
        {
            "Quel plafond ?": Reponse(
                reponse="Le cumul est plafonné à 15 %.",
                citations=[citation("contrat.md", "Le cumul est plafonné à 15 %.")],
                duree_ms=40,
            ),
            "Combien de jours ?": Reponse(
                reponse="Trois jours.",
                citations=[citation("conges.md", "Le télétravail : trois jours par semaine.")],
                duree_ms=40,
            ),
            "Quelle est la capitale de la Mongolie ?": Reponse(
                reponse="Hors corpus.", citations=[], hors_corpus=True, duree_ms=20
            ),
        }
    )
    resultats = [evaluer(client, JEU, Configuration(nom="unique"))]

    console = rapport.en_console(resultats, actives=False)
    assert "unique" in console
    assert "\033[" not in console

    document = rapport.en_html(resultats, "Jeu de test")
    assert document.startswith("<!DOCTYPE html>")
    assert "Jeu de test" in document

    import json

    donnees = json.loads(rapport.en_json(resultats))
    assert donnees[0]["metriques"]["recall_at_1"] == 1.0


def test_html_echappe_les_contenus():
    client = ClientSimule(
        {
            "Quel plafond ?": Reponse(reponse="", citations=[], hors_corpus=True, duree_ms=10),
            "Combien de jours ?": Reponse(reponse="", citations=[], hors_corpus=True, duree_ms=10),
            "Quelle est la capitale de la Mongolie ?": Reponse(
                reponse="", citations=[], hors_corpus=True, duree_ms=10
            ),
        }
    )
    resultats = [evaluer(client, JEU, Configuration(nom="<script>alert(1)</script>"))]
    assert "<script>alert(1)</script>" not in rapport.en_html(resultats, "jeu")
