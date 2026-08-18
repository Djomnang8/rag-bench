"""Client HTTP de l'API DocuRAG, sans dependance externe."""

from __future__ import annotations

import json
import time
import urllib.error
import urllib.request
from dataclasses import dataclass, field


class ApiIndisponible(RuntimeError):
    """Levee quand l'API interrogee ne repond pas."""


@dataclass
class Citation:
    document: str
    section: str
    texte: str
    score: float


@dataclass
class Reponse:
    reponse: str
    citations: list[Citation] = field(default_factory=list)
    hors_corpus: bool = False
    duree_ms: float = 0.0

    @property
    def documents(self) -> list[str]:
        return [citation.document for citation in self.citations]

    @property
    def passages(self) -> list[str]:
        return [citation.texte for citation in self.citations]


@dataclass(frozen=True)
class Configuration:
    """Une combinaison de reglages a evaluer."""

    nom: str
    canal: str = "hybride"
    sans_reordonnancement: bool = False
    passages_retenus: int = 5
    seuil: float | None = None

    def en_charge(self, question: str) -> dict:
        charge: dict = {
            "question": question,
            "canal": self.canal,
            "passagesRetenus": self.passages_retenus,
            "sansReordonnancement": self.sans_reordonnancement,
        }
        if self.seuil is not None:
            charge["seuil"] = self.seuil
        return charge


class ClientDocuRag:
    def __init__(self, base: str = "http://localhost:8300", delai: float = 60.0):
        self.base = base.rstrip("/")
        self.delai = delai
        self._documents: dict[str, str] = {}

    def sante(self) -> dict:
        return self._lire("GET", "/api/sante")

    def _lire(self, methode: str, chemin: str, charge: dict | None = None) -> dict:
        requete = urllib.request.Request(self.base + chemin, method=methode)
        requete.add_header("Content-Type", "application/json")
        donnees = json.dumps(charge).encode() if charge is not None else None
        try:
            with urllib.request.urlopen(requete, donnees, timeout=self.delai) as reponse:
                return json.loads(reponse.read().decode())
        except urllib.error.URLError as erreur:
            raise ApiIndisponible(f"{self.base} injoignable : {erreur}") from erreur

    def _chemin_document(self, identifiant: str) -> str:
        """Le chemin du document, mis en cache : l'API ne le renvoie pas dans
        les citations, et l'interroger a chaque fois fausserait les latences."""
        if not self._documents:
            for document in self._lire("GET", "/api/documents"):
                self._documents[document["id"]] = document["chemin"]
        return self._documents.get(identifiant, identifiant)

    def demander(self, question: str, configuration: Configuration) -> Reponse:
        depart = time.perf_counter()
        corps = self._lire("POST", "/api/questions", configuration.en_charge(question))
        duree = (time.perf_counter() - depart) * 1000

        citations = [
            Citation(
                document=self._chemin_document(citation["documentId"]),
                section=citation.get("section", ""),
                texte=citation.get("texte", ""),
                score=float(citation.get("score", 0.0)),
            )
            for citation in corps.get("citations", [])
        ]

        return Reponse(
            reponse=corps.get("reponse", ""),
            citations=citations,
            hors_corpus=bool(corps.get("horsCorpus")),
            duree_ms=duree,
        )
