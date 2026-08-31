# Charte de sécurité informatique

Document interne TechnoBat SARL — référence SEC-01, applicable à tout le
personnel et aux prestataires. Document de démonstration.

## Comptes et mots de passe

Chaque personne dispose d'un compte nominatif. Le partage d'identifiants est
interdit, y compris entre membres d'une même équipe et y compris temporairement.

Un mot de passe compte au minimum **quatorze caractères** et mêle majuscules,
minuscules, chiffres et symboles. Il est renouvelé au moins tous les **douze
mois**, et immédiatement en cas de soupçon de compromission.

L'authentification à deux facteurs est **obligatoire** pour la messagerie, l'accès
au code source, la console d'hébergement et tout accès administrateur. Elle
s'appuie sur une application de génération de codes ; l'envoi par SMS n'est
accepté qu'à titre de secours.

## Postes de travail

Le poste est verrouillé dès que la personne s'en éloigne, et se verrouille
automatiquement après **dix minutes** d'inactivité. Le disque est chiffré
intégralement. L'installation de logiciels est soumise à l'accord du responsable
informatique.

## Données et secrets

Aucun secret — mot de passe, clé d'API, jeton, certificat — ne doit figurer dans
le code source, dans un ticket, dans un message de discussion ou dans un
document partagé. Les secrets sont stockés dans le coffre-fort d'entreprise.

Un secret exposé par erreur est considéré comme compromis, même si l'exposition a
duré quelques secondes : il doit être **révoqué et remplacé**, jamais simplement
effacé de l'historique.

## Classification

| Niveau | Exemples | Diffusion |
|---|---|---|
| Public | Plaquette commerciale, offres d'emploi | Libre |
| Interne | Procédures, comptes rendus | Salariés et prestataires sous contrat |
| Confidentiel | Contrats, données clients, code source | Personnes désignées nommément |
| Secret | Données personnelles sensibles, secrets techniques | Direction et référents désignés |

Les données de niveau confidentiel ou secret ne sortent pas des outils validés
par l'entreprise. Leur transfert vers un service personnel de stockage en ligne
est une faute.

## Sauvegardes

Les bases de production sont sauvegardées quotidiennement, avec une rétention de
**trente jours**, et une copie hebdomadaire conservée **un an**. Une restauration
de test est réalisée chaque trimestre : une sauvegarde jamais restaurée n'est pas
une sauvegarde.

## Incidents

Tout incident — courriel suspect, perte de matériel, comportement anormal d'une
application — est signalé au référent sécurité dans l'heure. Signaler une erreur
que l'on a soi-même commise n'expose à aucune sanction ; la dissimuler, oui.

## Prestataires

Un prestataire reçoit un compte à durée limitée, restreint au strict nécessaire.
Ses accès sont revus tous les trois mois et supprimés le jour même de la fin de
sa mission.

## Mises à jour

Les correctifs de sécurité critiques sont appliqués sous **soixante-douze
heures** en production. Les autres suivent le cycle mensuel de maintenance.
