# Contrat de maintenance applicative CT-2024-118

Contrat conclu entre **TechnoBat SARL** (le Prestataire) et **Groupe Amani** (le Client).
Document de démonstration : entreprises et chiffres sont fictifs.

## Objet et périmètre

Le Prestataire assure la maintenance corrective et évolutive de la plateforme de
gestion de chantiers du Client, ainsi que l'hébergement de la base de données et
la supervision des sauvegardes. Sont exclus du périmètre : le développement de
nouveaux modules, la formation des utilisateurs finaux et la fourniture de
matériel.

## Durée et renouvellement

Le contrat prend effet le 1er mars 2024 pour une durée de vingt-quatre mois. Il
est renouvelable par tacite reconduction pour des périodes de douze mois, sauf
dénonciation par lettre recommandée avec accusé de réception adressée au moins
**trois mois** avant l'échéance.

## Niveaux de service

Le Prestataire s'engage sur une disponibilité de la plateforme de **99,5 %**
mesurée mensuellement, hors fenêtres de maintenance planifiée. Les fenêtres de
maintenance sont annoncées au minimum sept jours à l'avance et se tiennent le
dimanche entre 22 h et 2 h.

Les délais de prise en charge courent pendant les heures ouvrées, de 8 h à 18 h
du lundi au vendredi.

| Gravité | Description | Prise en charge | Rétablissement |
|---|---|---|---|
| Bloquante | La plateforme est inaccessible ou les données sont corrompues | 1 heure | 4 heures |
| Majeure | Une fonction essentielle est indisponible, sans contournement | 4 heures | 1 jour ouvré |
| Mineure | Gêne d'usage avec contournement possible | 1 jour ouvré | 5 jours ouvrés |

## Pénalités de retard

Le dépassement d'un délai de rétablissement ouvre droit à une pénalité calculée
sur la redevance mensuelle :

- incident bloquant : **2 %** par heure entamée de dépassement ;
- incident majeur : **1 %** par jour ouvré entamé ;
- incident mineur : **0,5 %** par jour ouvré entamé.

Le cumul des pénalités d'un même mois est plafonné à **15 %** de la redevance
mensuelle. Les pénalités sont déduites de la facture du mois suivant, sur
présentation d'un relevé d'incidents contradictoire.

Aucune pénalité n'est due lorsque l'indisponibilité résulte d'une coupure du
réseau électrique public, d'une défaillance de l'opérateur télécom du Client ou
d'une modification effectuée par le Client sans l'accord du Prestataire.

## Conditions financières

La redevance mensuelle forfaitaire s'élève à **1 850 000 FCFA hors taxes**. Elle
couvre vingt heures d'intervention par mois. Au-delà, les heures supplémentaires
sont facturées **28 000 FCFA hors taxes** de l'heure, sur devis accepté par écrit.

La facturation intervient le premier jour ouvré du mois pour le mois en cours. Le
règlement est dû à **trente jours fin de mois**.

La redevance est révisée annuellement à la date anniversaire, dans la limite de
**5 %** par an.

## Réversibilité

À la fin du contrat, quelle qu'en soit la cause, le Prestataire remet au Client
sous trente jours l'intégralité du code source, des scripts de déploiement, de la
documentation technique et un export complet de la base de données au format SQL.
Une prestation d'accompagnement de dix jours ouvrés est incluse.

## Confidentialité

Chaque partie s'engage à ne pas divulguer les informations de l'autre pendant la
durée du contrat et les **cinq années** qui suivent son terme.

## Résiliation

Chaque partie peut résilier de plein droit en cas de manquement grave non réparé
dans les trente jours suivant une mise en demeure. Le Client peut également
résilier si le taux de disponibilité mensuel est inférieur à 97 % pendant trois
mois consécutifs.

## Contacts

Le référent technique du Prestataire est joignable au numéro d'astreinte
communiqué à la signature. Les demandes sont déposées sur le portail de tickets ;
le courriel n'a valeur de déclaration qu'en cas d'indisponibilité du portail.
