"""
Tests du systeme de reference local.

Ecrits avec `unittest` de la bibliotheque standard, pas avec pytest : ce module
est precisement celui qui permet de faire tourner le banc sans rien installer.
Ses tests doivent suivre la meme regle, sinon la promesse ne tient plus.

    python -m unittest tests.test_reference -v
"""

from __future__ import annotations

import json
import os
import unittest

from rag_bench.client import Configuration
from rag_bench.reference import (
    GRILLE_REFERENCE,
    SEUIL_REFUS,
    CanalNonSupporte,
    SystemeReference,
    decouper,
    normaliser,
)

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LEXICAL = Configuration(nom="test", canal="lexical")


class TestNormalisation(unittest.TestCase):
    def test_retire_les_accents_et_la_casse(self):
        self.assertEqual(normaliser("Échéance RÉGLÉE"), ["echeance", "reglee"])

    def test_retire_les_mots_vides(self):
        self.assertEqual(normaliser("le contrat de la maintenance"), ["contrat", "maintenance"])

    def test_conserve_les_nombres_meme_courts(self):
        """« 15 % » et « 30 jours » sont exactement ce qu'on cherche dans un
        contrat. Les filtrer avec les mots courts serait une regression."""
        self.assertIn("15", normaliser("plafonne a 15 %"))
        self.assertIn("30", normaliser("sous 30 jours"))

    def test_retire_la_ponctuation(self):
        self.assertEqual(normaliser("penalites, retard : 15 %"), ["penalites", "retard", "15"])


class TestDecoupage(unittest.TestCase):
    def setUp(self):
        self.chemin = os.path.join(RACINE, "corpus", "politique-conges.md")

    def test_decoupe_par_section(self):
        passages = decouper(self.chemin)
        self.assertGreater(len(passages), 1)
        for p in passages:
            self.assertEqual(p.document, "politique-conges.md")
            self.assertTrue(p.section.strip())
            self.assertTrue(p.texte.strip())

    def test_les_jetons_incluent_le_titre_de_section(self):
        """Le titre porte souvent le terme le plus discriminant de la section.
        L'exclure ferait rater des questions qui reprennent son intitule."""
        passages = decouper(self.chemin)
        p = passages[0]
        for mot in normaliser(p.section):
            self.assertIn(mot, p.jetons)


class TestSystemeReference(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.systeme = SystemeReference()
        with open(os.path.join(RACINE, "jeux", "evaluation-docurag.json"),
                  encoding="utf-8") as f:
            cls.jeu = json.load(f)

    def test_indexe_les_six_documents(self):
        sante = self.systeme.sante()
        self.assertEqual(sante["documents"], 6)
        self.assertGreater(sante["passages"], 20)

    def test_refuse_le_canal_vectoriel(self):
        """Un systeme lexical n'a pas d'embeddings. Faire semblant produirait
        des lignes de comparaison identiques presentees comme un resultat."""
        with self.assertRaises(CanalNonSupporte):
            self.systeme.demander("question", Configuration(nom="x", canal="vectoriel"))

    def test_honore_le_nombre_de_passages(self):
        q = self.jeu["questions"][0]["question"]
        for k in (1, 3, 5):
            with self.subTest(k=k):
                r = self.systeme.demander(q, Configuration(nom="x", canal="lexical",
                                                           passages_retenus=k))
                self.assertLessEqual(len(r.citations), k)

    def test_honore_le_seuil_de_la_configuration(self):
        """Un seuil tres haut doit faire taire le systeme sur une question a
        laquelle il repondait."""
        q = self.jeu["questions"][0]["question"]
        self.assertFalse(self.systeme.demander(q, LEXICAL).hors_corpus)
        haut = Configuration(nom="x", canal="lexical", seuil=1000.0)
        self.assertTrue(self.systeme.demander(q, haut).hors_corpus)

    def test_une_reponse_hors_corpus_ne_cite_rien(self):
        r = self.systeme.demander("Quelle est la capitale de la Mongolie ?", LEXICAL)
        if r.hors_corpus:
            self.assertEqual(r.citations, [])

    def test_le_seuil_par_defaut_est_celui_qui_a_ete_calibre(self):
        """Verrouille le resultat de outils/calibrer-seuil.py. Si quelqu'un
        change la valeur sans relancer le calibrage, ce test le signale."""
        self.assertEqual(SEUIL_REFUS, 3.5)


class TestQualiteMesuree(unittest.TestCase):
    """Verrouille les chiffres publies dans le README.

    Ces bornes ne sont pas des objectifs : ce sont des garde-fous. Elles
    empechent une regression silencieuse de la recherche, et elles obligent a
    mettre le README a jour si les chiffres changent vraiment.
    """

    @classmethod
    def setUpClass(cls):
        cls.systeme = SystemeReference()
        with open(os.path.join(RACINE, "jeux", "evaluation-docurag.json"),
                  encoding="utf-8") as f:
            cls.jeu = json.load(f)

    def test_trouve_le_bon_document_dans_au_moins_80_pourcent_des_cas(self):
        bons = 0
        for q in self.jeu["questions"]:
            r = self.systeme.demander(q["question"], LEXICAL)
            if r.citations and r.citations[0].document == q["document"]:
                bons += 1
        taux = bons / len(self.jeu["questions"]) * 100
        self.assertGreaterEqual(taux, 80, f"bon document dans {taux:.0f} % des cas")

    def test_refuse_au_moins_80_pourcent_des_questions_hors_corpus(self):
        refus = sum(1 for q in self.jeu["hors_corpus"]
                    if self.systeme.demander(q, LEXICAL).hors_corpus)
        taux = refus / len(self.jeu["hors_corpus"]) * 100
        self.assertGreaterEqual(taux, 80, f"refus corrects dans {taux:.0f} % des cas")

    def test_ne_se_tait_jamais_a_tort(self):
        """Au seuil calibre, aucune vraie question ne doit rester sans reponse.
        C'est la contrepartie exigee du choix de 3,5 plutot que 5,0."""
        silences = [q["id"] for q in self.jeu["questions"]
                    if self.systeme.demander(q["question"], LEXICAL).hors_corpus]
        self.assertEqual(silences, [], f"silences a tort : {silences}")


class TestGrille(unittest.TestCase):
    def test_la_grille_ne_contient_que_du_lexical(self):
        """Une grille qui contiendrait un canal vectoriel ferait lever le
        systeme de reference en pleine campagne."""
        for cfg in GRILLE_REFERENCE:
            with self.subTest(configuration=cfg.nom):
                self.assertEqual(cfg.canal, "lexical")

    def test_la_grille_fait_varier_quelque_chose(self):
        """Six configurations identiques produiraient six lignes identiques
        presentees comme une comparaison. C'est le defaut que cette grille
        dediee corrige."""
        signatures = {(c.passages_retenus, c.seuil) for c in GRILLE_REFERENCE}
        self.assertEqual(len(signatures), len(GRILLE_REFERENCE))


if __name__ == "__main__":
    unittest.main(verbosity=2)
