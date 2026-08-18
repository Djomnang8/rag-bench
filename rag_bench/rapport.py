"""Restitution : console, JSON et rapport HTML autonome."""

from __future__ import annotations

import datetime as dt
import html
import json
import os
import sys

from rag_bench.experience import Resultat

VERT = "\033[1;32m"
VIOLET = "\033[1;35m"
GRIS = "\033[1;90m"
GRAS = "\033[1m"
FIN = "\033[0m"

COLONNES = [
    ("Configuration", 34),
    ("R@1", 7),
    ("R@3", 7),
    ("MRR", 7),
    ("Couv.", 7),
    ("Ancr.", 7),
    ("Refus", 7),
    ("Med ms", 8),
]


def couleurs_actives(flux=None) -> bool:
    flux = flux or sys.stdout
    if os.environ.get("NO_COLOR"):
        return False
    return bool(getattr(flux, "isatty", lambda: False)())


def _teinter(texte: str, code: str, actives: bool) -> str:
    return f"{code}{texte}{FIN}" if actives else texte


def _pourcent(valeur: float) -> str:
    return f"{valeur * 100:.0f} %"


def en_console(resultats: list[Resultat], actives: bool | None = None) -> str:
    actives = couleurs_actives() if actives is None else actives
    lignes: list[str] = []

    entete = "".join(nom.ljust(largeur) for nom, largeur in COLONNES)
    lignes.append("")
    lignes.append(_teinter(entete, GRAS, actives))
    lignes.append("─" * len(entete))

    meilleur = max((resultat.agregat.mrr for resultat in resultats), default=0.0)

    for resultat in resultats:
        agregat = resultat.agregat
        cellules = [
            resultat.configuration.nom[:33].ljust(COLONNES[0][1]),
            _pourcent(agregat.recall_at_1).ljust(COLONNES[1][1]),
            _pourcent(agregat.recall_at_3).ljust(COLONNES[2][1]),
            f"{agregat.mrr:.3f}".ljust(COLONNES[3][1]),
            _pourcent(agregat.couverture).ljust(COLONNES[4][1]),
            _pourcent(agregat.ancrage).ljust(COLONNES[5][1]),
            _pourcent(agregat.refus_correct).ljust(COLONNES[6][1]),
            f"{agregat.latence_mediane_ms:.0f}".ljust(COLONNES[7][1]),
        ]
        ligne = "".join(cellules)
        # La meilleure configuration ressort : c'est la conclusion de la campagne.
        lignes.append(_teinter(ligne, VERT, actives) if agregat.mrr >= meilleur else ligne)

    lignes.append("")
    lignes.append(
        _teinter(
            "R@k et MRR portent sur le PASSAGE qui porte la reponse, pas sur le document : "
            "c'est le passage qui est transmis a la generation.",
            GRIS,
            actives,
        )
    )
    lignes.append(
        _teinter(
            "Couv. : part des termes attendus presents dans le passage de tete",
            GRIS,
            actives,
        )
    )
    lignes.append(
        _teinter(
            "Ancr. : part de la reponse litteralement presente dans les passages · "
            "Refus : questions hors corpus correctement refusees",
            GRIS,
            actives,
        )
    )
    lignes.append("")
    return "\n".join(lignes)


def en_json(resultats: list[Resultat]) -> str:
    return json.dumps(
        [
            {
                "configuration": {
                    "nom": resultat.configuration.nom,
                    "canal": resultat.configuration.canal,
                    "sans_reordonnancement": resultat.configuration.sans_reordonnancement,
                    "passages_retenus": resultat.configuration.passages_retenus,
                },
                "metriques": {
                    "recall_at_1": round(resultat.agregat.recall_at_1, 4),
                    "recall_at_3": round(resultat.agregat.recall_at_3, 4),
                    "recall_at_5": round(resultat.agregat.recall_at_5, 4),
                    "mrr": round(resultat.agregat.mrr, 4),
                    "document_recall_at_1": round(resultat.agregat.document_recall_at_1, 4),
                    "document_mrr": round(resultat.agregat.document_mrr, 4),
                    "couverture": round(resultat.agregat.couverture, 4),
                    "ancrage": round(resultat.agregat.ancrage, 4),
                    "refus_correct": round(resultat.agregat.refus_correct, 4),
                    "refus_abusif": round(resultat.agregat.refus_abusif, 4),
                    "latence_mediane_ms": round(resultat.agregat.latence_mediane_ms, 1),
                    "latence_p90_ms": round(resultat.agregat.latence_p90_ms, 1),
                    "questions": resultat.agregat.questions,
                },
                "echecs": [
                    {
                        "id": observation.identifiant,
                        "question": observation.question,
                        "attendu": observation.document_attendu,
                        "rang": observation.rang,
                        "retrouves": observation.documents_retrouves,
                    }
                    for observation in resultat.observations
                    if observation.rang is None or observation.rang > 1
                ],
            }
            for resultat in resultats
        ],
        ensure_ascii=False,
        indent=2,
    )


def _barre(valeur: float, reference: float) -> str:
    largeur = 0 if reference <= 0 else min(100, valeur / reference * 100)
    return f'<div class="barre"><span style="width:{largeur:.1f}%"></span></div>'


def en_html(resultats: list[Resultat], nom_jeu: str) -> str:
    date = dt.datetime.now().strftime("%d/%m/%Y à %H:%M")
    reference = max((resultat.agregat.mrr for resultat in resultats), default=1.0) or 1.0

    lignes = "".join(
        f"""
      <tr class="{'meilleure' if resultat.agregat.mrr >= reference else ''}">
        <td class="nom">{html.escape(resultat.configuration.nom)}</td>
        <td>{_pourcent(resultat.agregat.recall_at_1)}</td>
        <td>{_pourcent(resultat.agregat.recall_at_3)}</td>
        <td>{resultat.agregat.mrr:.3f}{_barre(resultat.agregat.mrr, reference)}</td>
        <td>{_pourcent(resultat.agregat.couverture)}</td>
        <td>{_pourcent(resultat.agregat.ancrage)}</td>
        <td>{_pourcent(resultat.agregat.refus_correct)}</td>
        <td>{resultat.agregat.latence_mediane_ms:.0f} ms</td>
      </tr>"""
        for resultat in resultats
    )

    meilleure = max(resultats, key=lambda resultat: resultat.agregat.mrr)
    echecs = [
        observation
        for observation in meilleure.observations
        if observation.rang is None or observation.rang > 1
    ]

    detail_echecs = (
        "".join(
            f"""
        <li>
          <code>{html.escape(observation.identifiant)}</code>
          {html.escape(observation.question)}
          <span class="attendu">attendu : {html.escape(observation.document_attendu)}</span>
          <span class="rang">{'non retrouvé' if observation.rang is None else f'rang {observation.rang}'}</span>
        </li>"""
            for observation in echecs
        )
        or "<li>Aucune : le bon document arrive en tête sur toutes les questions.</li>"
    )

    return f"""<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>rag-bench — {html.escape(nom_jeu)}</title>
<style>
  :root {{
    --bg:#f6f7fb; --surface:#fff; --border:#e2e5f0; --texte:#12141c; --doux:#5b6478;
    --pale:#858da3; --violet:#6d3bf5; --bleu:#2563eb; --vert:#16a34a;
  }}
  @media (prefers-color-scheme: dark) {{
    :root {{ --bg:#0b0d14; --surface:#141826; --border:#262c40; --texte:#ecf0f8;
             --doux:#98a0b5; --pale:#6f778d; --violet:#a78bfa; --bleu:#60a5fa; --vert:#4ade80; }}
  }}
  * {{ box-sizing:border-box; }}
  body {{ margin:0; padding:40px 24px; background:var(--bg); color:var(--texte);
         font:15px/1.6 'Inter','Segoe UI',system-ui,sans-serif; }}
  .page {{ max-width:1060px; margin:0 auto; }}
  h1 {{ font-size:28px; margin:0 0 4px;
        background:linear-gradient(120deg,var(--violet),var(--bleu));
        -webkit-background-clip:text; background-clip:text; color:transparent; }}
  .jeu {{ color:var(--doux); margin:0 0 28px; }}
  table {{ width:100%; border-collapse:collapse; background:var(--surface);
           border:1px solid var(--border); border-radius:12px; overflow:hidden; }}
  th, td {{ padding:12px 14px; text-align:right; border-bottom:1px solid var(--border);
            font-variant-numeric:tabular-nums; }}
  th {{ font-size:12px; text-transform:uppercase; letter-spacing:.06em; color:var(--pale);
        font-weight:600; background:var(--bg); }}
  th:first-child, td.nom {{ text-align:left; }}
  td.nom {{ font-weight:600; }}
  tr.meilleure td {{ color:var(--vert); }}
  .barre {{ height:4px; background:var(--border); border-radius:2px; margin-top:5px; }}
  .barre span {{ display:block; height:100%; border-radius:2px;
                 background:linear-gradient(90deg,var(--violet),var(--bleu)); }}
  h2 {{ font-size:17px; margin:36px 0 12px; }}
  ul {{ list-style:none; padding:0; margin:0; }}
  li {{ background:var(--surface); border:1px solid var(--border); border-left:3px solid var(--violet);
        border-radius:10px; padding:12px 16px; margin-bottom:8px; color:var(--doux); }}
  code {{ font-family:ui-monospace,monospace; color:var(--violet); margin-right:8px; }}
  .attendu, .rang {{ display:inline-block; margin-left:10px; font-size:13px; color:var(--pale); }}
  footer {{ margin-top:32px; color:var(--pale); font-size:13px; }}
</style>
</head>
<body>
<div class="page">
  <h1>rag-bench</h1>
  <p class="jeu">{html.escape(nom_jeu)} — {meilleure.agregat.questions} questions notées,
     {len(resultats)} configurations comparées</p>

  <table>
    <thead>
      <tr>
        <th>Configuration</th><th>R@1</th><th>R@3</th><th>MRR</th>
        <th>Couverture</th><th>Ancrage</th><th>Refus</th><th>Latence</th>
      </tr>
    </thead>
    <tbody>{lignes}</tbody>
  </table>

  <h2>Questions encore imparfaites — {html.escape(meilleure.configuration.nom)}</h2>
  <ul>{detail_echecs}</ul>

  <footer>Généré par rag-bench le {date}. Aucune API payante n'a été appelée.</footer>
</div>
</body>
</html>
"""
