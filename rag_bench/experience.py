"""Execution d'une campagne d'evaluation sur plusieurs configurations."""

from __future__ import annotations

from dataclasses import dataclass, field

from rag_bench import metriques
from rag_bench.client import ClientDocuRag, Configuration, Reponse
from rag_bench.jeu import Jeu, Question


@dataclass
class Observation:
    """Ce qu'on a mesure pour une question, sous une configuration."""

    identifiant: str
    question: str
    document_attendu: str
    """Rang du premier passage qui porte reellement la reponse."""
    rang: int | None
    """Rang du premier passage venant du bon document, sans regarder son contenu."""
    rang_document: int | None
    couverture: float
    ancrage: float
    hors_corpus: bool
    duree_ms: float
    documents_retrouves: list[str] = field(default_factory=list)


@dataclass
class Resultat:
    configuration: Configuration
    observations: list[Observation]
    agregat: metriques.Agregat


# Grille par defaut : chaque ligne isole un seul facteur, pour que l'ecart
# observe soit attribuable a ce facteur et a rien d'autre.
GRILLE_PAR_DEFAUT: list[Configuration] = [
    Configuration(nom="Hybride + reordonnancement (defaut)"),
    Configuration(nom="Hybride sans reordonnancement", sans_reordonnancement=True),
    Configuration(nom="Vectoriel seul", canal="vectoriel"),
    Configuration(nom="Lexical seul (BM25)", canal="lexical"),
    Configuration(nom="Hybride, 3 passages", passages_retenus=3),
    Configuration(nom="Hybride, 10 passages", passages_retenus=10),
]


def evaluer_question(
    client: ClientDocuRag, question: Question, configuration: Configuration
) -> Observation:
    reponse: Reponse = client.demander(question.question, configuration)
    documents = reponse.documents
    rang = metriques.rang_du_bon_passage(
        documents, reponse.passages, question.document, question.termes_attendus
    )
    rang_document = metriques.rang_du_bon_document(documents, question.document)

    passage_en_tete = reponse.passages[0] if reponse.passages else ""

    return Observation(
        identifiant=question.identifiant,
        question=question.question,
        document_attendu=question.document,
        rang=rang,
        rang_document=rang_document,
        couverture=metriques.couverture_termes(passage_en_tete, question.termes_attendus),
        ancrage=metriques.ancrage(reponse.reponse, reponse.passages),
        hors_corpus=reponse.hors_corpus,
        duree_ms=reponse.duree_ms,
        documents_retrouves=documents,
    )


def evaluer(
    client: ClientDocuRag,
    jeu: Jeu,
    configuration: Configuration,
    sur_progression=None,
) -> Resultat:
    observations: list[Observation] = []

    for question in jeu.questions:
        observations.append(evaluer_question(client, question, configuration))
        if sur_progression:
            sur_progression(question.identifiant)

    # Les questions hors corpus ne sont pas notees sur la recuperation : la
    # seule bonne reponse est le refus.
    refus = []
    for question in jeu.hors_corpus:
        reponse = client.demander(question, configuration)
        refus.append(1.0 if reponse.hors_corpus else 0.0)
        if sur_progression:
            sur_progression("hors-corpus")

    rangs = [observation.rang for observation in observations]
    rangs_documents = [observation.rang_document for observation in observations]
    latences = [observation.duree_ms for observation in observations]

    agregat = metriques.Agregat(
        recall_at_1=metriques.moyenne([metriques.recall_at_k(rang, 1) for rang in rangs]),
        recall_at_3=metriques.moyenne([metriques.recall_at_k(rang, 3) for rang in rangs]),
        recall_at_5=metriques.moyenne([metriques.recall_at_k(rang, 5) for rang in rangs]),
        mrr=metriques.moyenne([metriques.reciproque(rang) for rang in rangs]),
        document_recall_at_1=metriques.moyenne(
            [metriques.recall_at_k(rang, 1) for rang in rangs_documents]
        ),
        document_mrr=metriques.moyenne([metriques.reciproque(rang) for rang in rangs_documents]),
        couverture=metriques.moyenne([observation.couverture for observation in observations]),
        ancrage=metriques.moyenne([observation.ancrage for observation in observations]),
        refus_correct=metriques.moyenne(refus),
        refus_abusif=metriques.moyenne(
            [1.0 if observation.hors_corpus else 0.0 for observation in observations]
        ),
        latence_mediane_ms=metriques.centile(latences, 0.5),
        latence_p90_ms=metriques.centile(latences, 0.9),
        questions=len(observations),
    )

    return Resultat(configuration=configuration, observations=observations, agregat=agregat)


def campagne(
    client: ClientDocuRag,
    jeu: Jeu,
    grille: list[Configuration] | None = None,
    sur_progression=None,
) -> list[Resultat]:
    return [
        evaluer(client, jeu, configuration, sur_progression)
        for configuration in (grille or GRILLE_PAR_DEFAUT)
    ]
