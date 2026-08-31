"""
reference.py — Un systeme RAG de reference, local, en bibliotheque standard.

POURQUOI CE MODULE EXISTE
-------------------------
Jusqu'ici, rag-bench ne savait mesurer qu'un DocuRAG en fonctionnement : il
fallait PostgreSQL, pgvector, un `npm install` et un serveur demarre. Autrement
dit, personne d'exterieur ne pouvait reproduire les chiffres publies — et des
chiffres non reproductibles n'ont aucune valeur dans un rapport d'evaluation.

Ce module fournit un systeme de reference qui tourne sans rien installer :
decoupage par section, recherche BM25, seuil de refus. Il remplit deux roles.

1. Il rend le banc **executable partout**, y compris en integration continue.
2. Il donne une **base de comparaison**. Un score de 0,82 ne veut rien dire
   isolement. Compare a une reference lexicale simple, il devient une
   information : la recherche hybride de DocuRAG apporte-t-elle vraiment
   quelque chose, et combien ?

Un banc d'evaluation sans baseline mesure dans le vide.

CE QUE CE SYSTEME N'EST PAS
---------------------------
Ce n'est pas un concurrent de DocuRAG. Il n'a ni embeddings, ni comprehension
semantique, ni generation de reponse : il retrouve des passages et les restitue.
C'est justement ce qui en fait une reference honnete — il represente le
minimum qu'on peut atteindre sans modele.
"""

from __future__ import annotations

import math
import os
import re
import time
import unicodedata
from collections import Counter
from dataclasses import dataclass

from rag_bench.client import Citation, Configuration, Reponse

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CORPUS = os.path.join(RACINE, "corpus")

# Mots vides francais. Liste courte et assumee : une liste exhaustive retirerait
# des termes porteurs de sens dans un corpus juridique (« sous », « contre »,
# « sans » changent le sens d'une clause).
MOTS_VIDES = {
    "le", "la", "les", "un", "une", "des", "du", "de", "d", "l", "et", "ou",
    "a", "au", "aux", "en", "dans", "par", "pour", "sur", "est", "sont", "que",
    "qui", "quoi", "dont", "ce", "cette", "ces", "il", "elle", "on", "nous",
    "vous", "ils", "elles", "se", "sa", "son", "ses", "leur", "leurs", "y",
    "plus", "moins", "tout", "tous", "toute", "toutes", "etre", "avoir",
    "quel", "quelle", "quels", "quelles", "comment", "combien", "quand", "ou",
}

# Parametres BM25 usuels. k1 regle la saturation de la frequence d'un terme,
# b la normalisation par la longueur du passage.
K1 = 1.5
B = 0.75

# En dessous de ce score, le systeme se tait plutot que de repondre au hasard.
#
# Cette valeur est CALIBREE, pas choisie : `outils/calibrer-seuil.py` balaie les
# seuils et compte les bonnes decisions sur les 22 questions du corpus et les 10
# questions hors corpus. Resultat sur ce jeu :
#
#     seuil 2,2  ->  25/32 bonnes decisions  (60 % de refus corrects)
#     seuil 3,5  ->  28/32 bonnes decisions  (90 %, aucun silence a tort)
#     seuil 5,0  ->  28/32 bonnes decisions  (100 %, mais 2 silences a tort)
#
# On retient 3,5 : a nombre egal de bonnes decisions, le seuil le plus bas est
# preferable, parce qu'un silence a tort coute plus cher qu'un refus manque —
# l'utilisateur qui n'obtient pas de reponse a une question legitime abandonne
# l'outil, celui qui obtient une reponse hors sujet la corrige.
#
# La premiere version de ce fichier posait 2,2 sans justification. L'outil de
# calibrage a montre que c'etait un mauvais choix.
SEUIL_REFUS = 3.5


def normaliser(texte: str) -> list[str]:
    """Minuscules, sans accents, decoupe sur les non-alphanumeriques."""
    sans_accent = "".join(
        c for c in unicodedata.normalize("NFD", texte.lower())
        if unicodedata.category(c) != "Mn"
    )
    mots = re.findall(r"[a-z0-9]+", sans_accent)
    # Les nombres sont conserves meme courts : « 15 % » et « 30 jours » sont
    # exactement ce qu'on cherche dans un contrat.
    return [m for m in mots if m not in MOTS_VIDES and (len(m) > 2 or m.isdigit())]


class CanalNonSupporte(NotImplementedError):
    """Levee quand on demande a la reference un canal qu'elle ne sait pas faire."""


# Grille dediee au systeme de reference. Elle ne fait varier que ce qu'un
# systeme lexical peut REELLEMENT faire varier : le nombre de passages retenus
# et le seuil de refus. Les deux dernieres lignes sont les plus interessantes :
# elles montrent l'arbitrage precision / rappel sur le refus, qui est la vraie
# decision d'ingenierie d'un systeme RAG.
GRILLE_REFERENCE = [
    Configuration(nom="BM25, 1 passage", canal="lexical", passages_retenus=1),
    Configuration(nom="BM25, 3 passages", canal="lexical", passages_retenus=3),
    Configuration(nom="BM25, 5 passages (defaut, seuil 3,5)", canal="lexical", passages_retenus=5),
    Configuration(nom="BM25, 10 passages", canal="lexical", passages_retenus=10),
    Configuration(nom="BM25, seuil de refus bas (2,0)", canal="lexical", seuil=2.0),
    Configuration(nom="BM25, seuil de refus haut (5,0)", canal="lexical", seuil=5.0),
]


@dataclass
class Passage:
    document: str
    section: str
    texte: str
    jetons: list[str]


def decouper(chemin: str) -> list[Passage]:
    """
    Decoupe un document Markdown par section de niveau 2.

    Le decoupage par section plutot que par nombre de caracteres est un choix :
    dans un contrat, une clause est une unite de sens. La couper au milieu
    produit des passages qui citent une obligation sans sa condition.
    """
    nom = os.path.basename(chemin)
    with open(chemin, encoding="utf-8") as f:
        contenu = f.read()

    passages: list[Passage] = []
    section = "(preambule)"
    tampon: list[str] = []

    def vider():
        texte = "\n".join(tampon).strip()
        if texte:
            passages.append(Passage(nom, section, texte, normaliser(section + " " + texte)))

    for ligne in contenu.splitlines():
        if ligne.startswith("## "):
            vider()
            section = ligne[3:].strip()
            tampon = []
        elif ligne.startswith("# "):
            if not passages and not tampon:
                section = ligne[2:].strip()
        else:
            tampon.append(ligne)
    vider()

    return passages


class SystemeReference:
    """
    Systeme RAG lexical. Meme interface que ClientDocuRag : `sante()` et
    `demander()`, pour que le banc puisse evaluer l'un ou l'autre sans
    changer une ligne.
    """

    def __init__(self, dossier: str = CORPUS, seuil: float = SEUIL_REFUS):
        self.seuil = seuil
        self.passages: list[Passage] = []
        for nom in sorted(os.listdir(dossier)):
            if nom.endswith(".md") and nom != "PROVENANCE.md":
                self.passages.extend(decouper(os.path.join(dossier, nom)))

        if not self.passages:
            raise RuntimeError(f"Aucun passage trouve dans {dossier}")

        # Index inverse et statistiques BM25, calcules une fois.
        self.n = len(self.passages)
        self.longueur_moyenne = sum(len(p.jetons) for p in self.passages) / self.n
        self.frequences = [Counter(p.jetons) for p in self.passages]

        documents_par_terme: Counter = Counter()
        for f in self.frequences:
            documents_par_terme.update(f.keys())
        self.idf = {
            terme: math.log(1 + (self.n - df + 0.5) / (df + 0.5))
            for terme, df in documents_par_terme.items()
        }

    def sante(self) -> dict:
        return {
            "statut": "ok",
            "systeme": "reference-bm25",
            "passages": self.n,
            "documents": len({p.document for p in self.passages}),
        }

    def _scorer(self, jetons_question: list[str]) -> list[tuple[float, int]]:
        scores = []
        for i, freq in enumerate(self.frequences):
            longueur = len(self.passages[i].jetons) or 1
            s = 0.0
            for terme in jetons_question:
                if terme not in freq:
                    continue
                tf = freq[terme]
                s += self.idf.get(terme, 0.0) * (
                    tf * (K1 + 1) / (tf + K1 * (1 - B + B * longueur / self.longueur_moyenne))
                )
            if s > 0:
                scores.append((s, i))
        scores.sort(reverse=True)
        return scores

    def demander(self, question: str, configuration: Configuration) -> Reponse:
        # Ce systeme est PUREMENT LEXICAL : il n'a pas d'embeddings. Faire
        # semblant d'honorer un canal vectoriel ou hybride produirait six lignes
        # de resultats identiques presentees comme une comparaison — c'est-a-dire
        # un rapport d'evaluation qui ment. On refuse explicitement.
        if configuration.canal not in ("lexical", "hybride"):
            raise CanalNonSupporte(
                f"Le systeme de reference est lexical : il ne sait pas evaluer le canal "
                f"« {configuration.canal} ». Utilisez la grille dediee "
                f"(GRILLE_REFERENCE) ou evaluez DocuRAG."
            )

        depart = time.perf_counter()
        jetons = normaliser(question)
        scores = self._scorer(jetons)
        duree = (time.perf_counter() - depart) * 1000

        # Ces deux reglages-la, la reference sait vraiment les faire varier.
        seuil = configuration.seuil if configuration.seuil is not None else self.seuil
        retenus = max(1, configuration.passages_retenus)

        if not scores or scores[0][0] < seuil:
            # Se taire est une reponse. Un systeme qui repond toujours quelque
            # chose est un systeme qui invente quand il ne sait pas.
            return Reponse(
                reponse="Le corpus ne contient pas d'element permettant de repondre.",
                citations=[], hors_corpus=True, duree_ms=duree,
            )

        citations = [
            Citation(
                document=self.passages[i].document,
                section=self.passages[i].section,
                texte=self.passages[i].texte,
                score=round(s, 3),
            )
            for s, i in scores[:retenus]
        ]

        # Pas de generation : la « reponse » est le meilleur passage. C'est
        # volontaire — ce module mesure la RECHERCHE, pas la redaction.
        return Reponse(
            reponse=citations[0].texte,
            citations=citations,
            hors_corpus=False,
            duree_ms=duree,
        )
