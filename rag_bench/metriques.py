"""Metriques de recuperation et de generation.

Deux familles, qu'il ne faut jamais confondre :

- **Recuperation** — le bon passage est-il remonte, et a quel rang ? C'est la
  seule partie que l'on peut mesurer sans juger le style d'une reponse.
- **Generation** — la reponse s'appuie-t-elle bien sur les passages fournis, et
  le systeme se tait-il quand il ne sait pas ?

Toutes les mesures sont deterministes et calculables a la main sur un petit
echantillon : c'est la condition pour qu'un chiffre soit discutable.
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass


def normaliser(texte: str) -> str:
    """Minuscules, sans accents, espaces reduits : la comparaison de termes ne
    doit pas echouer sur « échéance » contre « echeance »."""
    sans_accents = "".join(
        caractere
        for caractere in unicodedata.normalize("NFD", texte.lower())
        if unicodedata.category(caractere) != "Mn"
    )
    return re.sub(r"\s+", " ", sans_accents).strip()


def rang_du_bon_document(documents: list[str], attendu: str) -> int | None:
    """Rang (a partir de 1) du premier passage venant du document attendu."""
    cible = normaliser(attendu)
    for rang, document in enumerate(documents, start=1):
        if normaliser(document) == cible:
            return rang
    return None


# Part des termes attendus qu'un passage doit contenir pour etre juge « bon ».
SEUIL_PASSAGE = 0.5


def rang_du_bon_passage(
    documents: list[str],
    passages: list[str],
    document_attendu: str,
    termes_attendus: list[str],
) -> int | None:
    """Rang du premier passage qui vient du bon document **et** porte la reponse.

    La mesure au niveau du document est trop indulgente : avec un corpus de six
    documents aux sujets distincts, presque toute configuration met le bon
    document en tete, et toutes se valent artificiellement. Ce qui compte
    reellement pour la generation, c'est que le passage transmis contienne
    l'information — d'ou cette mesure au niveau du passage.
    """
    cible = normaliser(document_attendu)
    for rang, (document, passage) in enumerate(zip(documents, passages), start=1):
        if normaliser(document) != cible:
            continue
        if couverture_termes(passage, termes_attendus) >= SEUIL_PASSAGE:
            return rang
    return None


def recall_at_k(rang: int | None, k: int) -> float:
    """1 si le bon document apparait dans les k premiers, 0 sinon."""
    return 1.0 if rang is not None and rang <= k else 0.0


def reciproque(rang: int | None) -> float:
    """Inverse du rang : 1 si en tete, 0,5 en deuxieme, 0 si absent."""
    return 1.0 / rang if rang else 0.0


def couverture_termes(texte: str, termes: list[str]) -> float:
    """Part des termes attendus reellement presents dans le texte."""
    if not termes:
        return 1.0
    contenu = normaliser(texte)
    trouves = sum(1 for terme in termes if normaliser(terme) in contenu)
    return trouves / len(termes)


def ancrage(reponse: str, passages: list[str], longueur_extrait: int = 40) -> float:
    """Part de la reponse qui se retrouve litteralement dans les passages.

    Mesure grossiere mais honnete de l'hallucination : on decoupe la reponse en
    fenetres de mots et on regarde combien d'entre elles apparaissent dans le
    contexte fourni. Une reponse entierement inventee tombe a zero.

    Ce n'est pas un juge automatique a base de modele : c'est deliberement une
    mesure que l'on peut refaire a la main.
    """
    if not reponse.strip():
        return 0.0
    if not passages:
        return 0.0

    contexte = normaliser(" ".join(passages))
    mots = normaliser(reponse).split()
    if not mots:
        return 0.0

    taille = 5
    if len(mots) <= taille:
        return 1.0 if " ".join(mots) in contexte else 0.0

    fenetres = [" ".join(mots[i : i + taille]) for i in range(0, len(mots) - taille + 1)]
    ancrees = sum(1 for fenetre in fenetres if fenetre in contexte)
    return ancrees / len(fenetres)


@dataclass
class Agregat:
    """Moyennes sur l'ensemble d'un jeu de questions.

    Les mesures `recall_*` et `mrr` portent sur le **passage** : c'est ce qui est
    reellement transmis a la generation. Les mesures `document_*` gardent la vue
    au niveau du document, plus indulgente, pour situer l'ecart entre les deux.
    """

    recall_at_1: float = 0.0
    recall_at_3: float = 0.0
    recall_at_5: float = 0.0
    mrr: float = 0.0
    document_recall_at_1: float = 0.0
    document_mrr: float = 0.0
    couverture: float = 0.0
    ancrage: float = 0.0
    """Part des questions hors corpus correctement refusees."""
    refus_correct: float = 0.0
    """Part des questions du corpus refusees a tort : le silence de trop."""
    refus_abusif: float = 0.0
    latence_mediane_ms: float = 0.0
    latence_p90_ms: float = 0.0
    questions: int = 0


def moyenne(valeurs: list[float]) -> float:
    return sum(valeurs) / len(valeurs) if valeurs else 0.0


def centile(valeurs: list[float], part: float) -> float:
    """Centile par interpolation basse, suffisant et sans dependance."""
    if not valeurs:
        return 0.0
    ordonnees = sorted(valeurs)
    position = min(len(ordonnees) - 1, int(round(part * (len(ordonnees) - 1))))
    return ordonnees[position]
