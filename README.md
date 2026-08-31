# rag-bench — banc d'évaluation d'un système RAG

Mesure ce qu'un système RAG fait réellement : le bon passage remonte-t-il, la
réponse s'appuie-t-elle sur les documents, le système se tait-il quand il ne
sait pas, et à quel prix en latence. Compare plusieurs configurations et **dit
laquelle est meilleure, avec des chiffres**.

**Stack** : Python 3.10+ · bibliothèque standard uniquement · pytest ·
GitHub Actions

**Rôle** : conception et développement (projet personnel) — Emmanuella Joyce DJOMNANG

![Rapport HTML autonome de rag-bench : un tableau comparant les configurations evaluees, avec pour chacune le rappel, le MRR, la couverture, l'ancrage, le taux de refus et la latence, dans un theme sombre.](docs/02-rapport-html.png)

> **Zéro dépendance, zéro euro.** `urllib`, `json`, `unicodedata` : tout vient
> de la bibliothèque standard. Aucune API payante n'est appelée — ni pour le
> système évalué ([DocuRAG](https://github.com/Djomnang8/docurag) tourne
> entièrement en local), ni pour l'évaluation elle-même : les métriques sont
> calculées, pas déléguées à un modèle juge.

---

## Utilisation

**Sans rien installer** — évalue le système de référence local :

```bash
python -m rag_bench --reference
```

**Sur DocuRAG** — demande PostgreSQL, pgvector et un serveur démarré :

```bash
pip install -e .

# DocuRAG doit tourner : cd docurag/serveur && npm run dev
rag-bench
rag-bench --html rapport.html --json resultats.json
rag-bench --minimum-mrr 0.80          # code de sortie 1 si la qualité régresse
```

| Option | Effet |
|---|---|
| `--reference` | Évalue le système de référence local, sans aucune installation |
| `--jeu FICHIER` | Jeu d'évaluation (défaut : `jeux/evaluation-docurag.json`) |
| `--api URL` | API à évaluer (défaut : `http://localhost:8300`) |
| `--html FICHIER` | Rapport HTML autonome, thèmes clair et sombre |
| `--json FICHIER` | Résultats exploitables par un autre outil |
| `--minimum-mrr` | Seuil de non-régression, pour bloquer une CI |

---

## Reproduire les chiffres sans rien installer

Un banc d'évaluation dont personne ne peut reproduire les résultats ne vaut rien.
Jusqu'à cette version, `rag-bench` exigeait un DocuRAG en fonctionnement —
PostgreSQL, pgvector, `npm install`, serveur démarré. Autrement dit : personne
d'extérieur ne vérifiait jamais rien.

```bash
python -m rag_bench --reference
```

Une commande, aucune installation, aucun service. Le drapeau `--reference` évalue
un **système RAG local** livré avec le banc : découpage par section, recherche
BM25, seuil de refus, le tout en bibliothèque standard.

### Ce que ça mesure vraiment

| Configuration | R@1 | R@3 | MRR | Couv. | Ancr. | Refus |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| BM25, 1 passage | 73 % | 73 % | 0,727 | 70 % | 100 % | 90 % |
| BM25, 3 passages | 73 % | 86 % | 0,795 | 70 % | 100 % | 90 % |
| **BM25, 5 passages (défaut)** | **73 %** | **86 %** | **0,807** | **70 %** | **100 %** | **90 %** |
| BM25, 10 passages | 73 % | 86 % | 0,819 | 70 % | 100 % | 90 % |
| BM25, seuil de refus bas (2,0) | 73 % | 86 % | 0,807 | 70 % | 100 % | 60 % |
| BM25, seuil de refus haut (5,0) | 73 % | 82 % | 0,773 | 70 % | 91 % | 100 % |

Les deux dernières lignes portent l'essentiel : **monter le seuil de refus fait
passer le refus correct de 60 % à 100 %, mais coûte du rappel** (R@3 : 86 % → 82 %)
et de l'ancrage (100 % → 91 %). C'est l'arbitrage central d'un système RAG, et il
n'a pas de bonne réponse dans l'absolu.

### Ce que donne la campagne

![Sortie de la campagne d'évaluation : un tableau des six configurations du système de référence, avec pour chacune le rappel au rang 1 et 3, le MRR, la couverture des termes, l'ancrage, le taux de refus et la latence médiane.](docs/03-systeme-reference.png)

Six configurations, une seule commande, aucune installation. Les deux dernières
lignes portent l'essentiel : **monter le seuil de refus fait passer le refus
correct de 60 % à 100 %, mais coûte du rappel et de l'ancrage**.

### Le seuil de refus est calibré, pas choisi

![Sortie de l'outil de calibrage : pour treize valeurs de seuil, le nombre de refus corrects, de silences à tort, de bons documents retrouvés et le total des bonnes décisions. Le seuil 3,5 est marqué comme meilleur compromis avec 28 bonnes décisions sur 32.](docs/04-calibrage-seuil.png)

L'outil balaie les seuils et compte les bonnes décisions. **La première version
posait 2,2 sans justification — l'outil a montré que c'était un mauvais choix**,
25 bonnes décisions contre 28 à 3,5.


Un seuil écrit en dur sans justification est indéfendable. `outils/calibrer-seuil.py`
balaie les valeurs et compte les bonnes décisions sur les 22 questions du corpus
et les 10 questions hors corpus :

| Seuil | Refus corrects | Silences à tort | Bon document | Bonnes décisions |
| ---: | ---: | ---: | ---: | ---: |
| 0.0 | 6/10 (60 %) | 0/22 (0 %) | 19/22 (86 %) | **25/32** |
| 0.5 | 6/10 (60 %) | 0/22 (0 %) | 19/22 (86 %) | **25/32** |
| 1.0 | 6/10 (60 %) | 0/22 (0 %) | 19/22 (86 %) | **25/32** |
| 1.5 | 6/10 (60 %) | 0/22 (0 %) | 19/22 (86 %) | **25/32** |
| 2.0 | 6/10 (60 %) | 0/22 (0 %) | 19/22 (86 %) | **25/32** |
| 2.2 | 6/10 (60 %) | 0/22 (0 %) | 19/22 (86 %) | **25/32** |
| 2.5 | 6/10 (60 %) | 0/22 (0 %) | 19/22 (86 %) | **25/32** |
| 3.0 | 8/10 (80 %) | 0/22 (0 %) | 19/22 (86 %) | **27/32** |
| 3.5 | 9/10 (90 %) | 0/22 (0 %) | 19/22 (86 %) | **28/32** **←** |
| 4.0 | 9/10 (90 %) | 1/22 (5 %) | 19/22 (86 %) | **28/32** |
| 5.0 | 10/10 (100 %) | 2/22 (9 %) | 18/22 (82 %) | **28/32** |
| 6.0 | 10/10 (100 %) | 4/22 (18 %) | 17/22 (77 %) | **27/32** |
| 8.0 | 10/10 (100 %) | 7/22 (32 %) | 14/22 (64 %) | **24/32** |

**La première version posait 2,2 sans justification. L'outil a montré que c'était
un mauvais choix** — 25 bonnes décisions contre 28 à 3,5.

À nombre égal de bonnes décisions (3,5 et 5,0 font toutes deux 28/32), on retient
le seuil le plus bas : un **silence à tort** coûte plus cher qu'un refus manqué.
L'utilisateur qui n'obtient pas de réponse à une question légitime abandonne
l'outil ; celui qui obtient une réponse hors sujet la corrige.

### Une référence, pas un concurrent

Ce système n'a ni embeddings, ni compréhension sémantique, ni génération : il
retrouve des passages et les restitue. C'est ce qui en fait une référence
honnête — il représente **le minimum atteignable sans modèle**.

C'est aussi ce qui donne un sens aux chiffres de DocuRAG. Un MRR de 0,82 ne veut
rien dire isolément ; comparé à 0,807 obtenu par un BM25 de 200 lignes, il devient
une question : la recherche hybride justifie-t-elle PostgreSQL, pgvector et un
modèle d'embeddings ?

Le banc ne répond pas à cette question. Il la rend posable.

> **Il refuse de simuler ce qu'il ne sait pas faire.** Demander au système de
> référence un canal vectoriel lève une exception au lieu de renvoyer un résultat
> lexical déguisé. Six lignes de comparaison identiques présentées comme un
> résultat, c'est un rapport d'évaluation qui ment.

---

## Ce qui est mesuré

### Récupération — au niveau du **passage**, pas du document

C'est la décision de conception la plus importante du projet.

Mesurer « le bon document est-il remonté ? » est trop indulgent : avec un corpus
de six documents aux sujets distincts, presque toute configuration met le bon
document en tête, et **toutes se valent artificiellement**. C'est exactement ce
qu'a montré la première campagne — six configurations à 0,932 de MRR, dont une
qui ne fonctionnait pas du tout.

Ce qui compte pour la génération, c'est que le passage transmis **contienne
l'information**. La métrique retenue est donc le rang du premier passage qui
vient du bon document *et* porte au moins la moitié des termes attendus. Le
niveau document reste calculé, dans le JSON, pour situer l'écart entre les deux.

| Mesure | Définition |
|---|---|
| `R@1`, `R@3`, `R@5` | le bon passage est-il dans les k premiers |
| `MRR` | inverse de son rang : 1 en tête, 0,5 en deuxième, 0 s'il est absent |
| `Couverture` | part des termes attendus présents dans le passage de tête |

### Génération — ancrage et refus

| Mesure | Définition |
|---|---|
| `Ancrage` | part de la réponse qui se retrouve **littéralement** dans les passages fournis |
| `Refus` | questions hors corpus correctement refusées |
| `Refus abusif` | questions du corpus refusées à tort — le silence de trop |

L'ancrage est une mesure volontairement grossière : on découpe la réponse en
fenêtres de cinq mots et on compte celles qui apparaissent dans le contexte. Ce
n'est pas un juge automatique à base de modèle — c'est délibéré. Une mesure
qu'on peut refaire à la main est une mesure qu'on peut contester ; un juge LLM
coûte de l'argent, dérive d'une version à l'autre, et déplace simplement la
question de confiance.

---

## Résultats sur le corpus DocuRAG

22 questions notées, 10 questions hors corpus, 6 configurations, 192 appels.

![Sortie console d'une campagne rag-bench : la ligne de description du jeu et du systeme evalue, la progression des appels, puis le tableau des configurations avec leurs metriques.](docs/01-campagne-console.png)

Trois conclusions, dont deux qui n'étaient pas celles attendues.

**1. Le réordonnancement apporte peu ici — et il faut le dire.**
+0,008 de MRR et +2 points de couverture, pour un coût de latence indétectable.
Sur ce corpus, c'est marginal. Le garder se défend (il ne coûte rien), mais
prétendre qu'il « améliore nettement la pertinence » serait faux. Un corpus plus
large et plus redondant lui donnerait probablement plus de travail.

**2. La vraie valeur du canal vectoriel n'est pas la pertinence : c'est le refus.**
BM25 seul obtient 0,799 de MRR contre 0,841 — un écart réel mais modéré. En
revanche il ne refuse que **30 %** des questions hors corpus, contre **90 %**
pour l'hybride. La raison est structurelle : BM25 trouve toujours *quelque
chose* dès qu'un mot correspond, et son score n'est pas borné, donc il n'offre
aucun seuil exploitable. C'est le canal vectoriel qui permet de dire « je ne
sais pas ».

**3. Passer de 5 à 3 passages ne coûte rien.**
R@1, R@3, MRR, couverture et ancrage sont identiques à 3, 5 et 10 passages. Sur
ce corpus, transmettre 5 passages au lieu de 3 fait donc grossir le contexte de
67 % sans aucun gain mesurable. Avec un fournisseur facturé au jeton, c'est une
économie immédiate — et c'est typiquement le réglage qu'on laisse à sa valeur
par défaut faute de l'avoir mesuré.

Le rapport liste aussi les **questions encore imparfaites** : cinq sur
vingt-deux, avec le rang obtenu. C'est de là que part le prochain cycle
d'amélioration, pas d'une impression générale.

---

## Un bug trouvé grâce à la campagne

La première exécution a donné 0 % partout pour la configuration « Lexical seul ».
Ce n'était pas la mesure qui était fausse, mais le système mesuré : DocuRAG
appliquait son seuil de pertinence à la similarité vectorielle même en recherche
purement lexicale — où cette similarité n'existe pas et vaut donc zéro. Toutes
les questions étaient refusées.

Le bug est corrigé côté DocuRAG, avec un test de non-régression. C'est
précisément l'intérêt d'un banc d'évaluation : il ne mesure pas seulement la
qualité, il révèle des défauts qu'aucun test unitaire ne cherchait.

---

## Le jeu d'évaluation

`jeux/evaluation-docurag.json` — 22 questions écrites à la main sur les six
documents du corpus, chacune avec le document attendu, les termes qui doivent
figurer dans le passage et la réponse de référence ; plus 10 questions hors
corpus.

Le chargement est strict : une question sans document attendu, un identifiant en
double ou un fichier vide lève une erreur explicite. Un jeu mal formé fausserait
toutes les mesures sans jamais lever d'exception — une question sans référence
compterait comme un échec systématique et ferait chuter le score d'une
configuration qui, elle, va très bien.

---

## Tests

```bash
python -m pytest
```

**31 tests**, tous hors ligne : les métriques sont vérifiées sur des cas
calculables de tête, et les campagnes tournent contre un client simulé qui
rejoue des réponses fixées d'avance. Aucun test n'a besoin de DocuRAG ni du
réseau.

---

## Intégration continue

La CI exécute les tests, puis une **campagne complète de bout en bout** : elle
clone DocuRAG, l'installe, indexe le corpus, démarre l'API et lance
`rag-bench --minimum-mrr 0.75`. Le rapport HTML est publié en artefact de build.
Une régression de qualité fait échouer la CI, au même titre qu'un test cassé.

---

## Structure

```
rag_bench/
  jeu.py           chargement strict du jeu d'évaluation
  client.py        client HTTP de l'API évaluée, configurations
  reference.py     système RAG local BM25 — rend les chiffres reproductibles
  metriques.py     R@k, MRR, couverture, ancrage, centiles
  experience.py    grille de configurations, exécution, agrégation
  rapport.py       console, JSON, rapport HTML autonome
  cli.py           ligne de commande et code de sortie
corpus/            les 6 documents évalués, copiés depuis DocuRAG (voir PROVENANCE.md)
jeux/              jeu d'évaluation : 22 questions, 10 hors corpus
outils/
  calibrer-seuil.py  balaie les seuils de refus et montre l'arbitrage
tests/             45 fonctions de test hors ligne, dont 17 en unittest pur (zéro dépendance)
```
