# Provenance du corpus

Ces six documents sont une **copie** du corpus de démonstration de
[DocuRAG](https://github.com/Djomnang8/docurag) (`corpus/`), dupliquée ici
volontairement.

## Pourquoi dupliquer plutôt que référencer

Un banc d'évaluation doit pouvoir tourner **seul**. S'il dépend d'un autre dépôt
cloné au bon endroit, personne ne reproduira jamais ses chiffres — et des chiffres
non reproductibles ne valent rien dans un rapport d'évaluation.

Le coût de la duplication est réel : si le corpus de DocuRAG change, celui-ci
diverge. C'est accepté, et c'est pour cette raison que `outils/verifier-corpus.py`
compare les deux quand les deux dépôts sont côte à côte.

## Contenu

Six documents métier fictifs, rédigés pour la démonstration : un contrat de
maintenance, des conditions générales de vente, une charte de sécurité
informatique, une politique de congés, une procédure d'achats et un guide
d'intégration.

Aucune donnée réelle, aucune donnée personnelle.
