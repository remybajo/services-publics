# Services publics : ce que disent les chiffres publics

Rapports chiffrés sur l'état des services publics en France, construits uniquement à partir de données publiques ouvertes : santé, transports, La Poste, logement, éducation, et leur croisement par département.

Le site (`site_services_publics/`) s'ouvre sur la carte des mobilisations locales contre les fermetures depuis le 1er septembre 2026 (veille de la presse locale, un lien par article), puis réunit les six rapports, avec des cartes interactives par département. Chaque chiffre peut être recalculé à partir des scripts de ce dépôt ; chaque graphique est accompagné de ses limites.

## Organisation

| Étape | Fichiers | Rôle |
|---|---|---|
| 0. Téléchargement | `telecharger_observatoire.py` | Seul thème dont la source s'interroge en ligne : écrit l'instantané de l'observatoire dans `donnees_brutes/observatoire/` |
| 1. Nettoyage | `nettoyer_<thème>.py` | Lit les fichiers bruts de `donnees_brutes/<thème>/` et produit des CSV propres dans `donnees_propres/<thème>/` (anomalies signalées, jamais supprimées) |
| 2. Calcul | `calculer_chiffres_<thème>.py` | Calcule tous les chiffres d'un rapport dans `chiffres_<thème>.json`, chacun avec sa définition |
| 3. Rédaction | `generer_rapport_<thème>.py` | Produit `rapports/rapport_<thème>.html` à partir du JSON, sans aucun chiffre saisi à la main |
| 4. Site | `assembler_site.py` | Assemble `site_services_publics/` (menu commun et page d'accueil) |

Modules partagés : `graphiques_svg.py` (graphiques et formats français), `cartes_svg.py` (cartes par département), `lecture_xlsx.py` (lecture des fichiers Excel sans dépendance).

Python 3, bibliothèque standard uniquement. Pour tout rejouer :

```bash
python3 nettoyer_sante.py && python3 calculer_chiffres_sante.py && python3 generer_rapport_sante.py
python3 assembler_site.py
```

(même enchaînement pour `mobilisations`, `transports`, `poste`, `logement`, `education` ; `calculer_chiffres_comparaisons.py` rapporte ensuite les services à la population et les compare à l'Europe et à l'OCDE, avant la génération des rapports ; `calculer_chiffres_territoires.py` et `generer_rapport_territoires.py` croisent les cinq thèmes.)

## Mettre à jour les mobilisations

1. Ajouter ou modifier les luttes dans le tableau « Luttes locales contre les fermetures », puis l'exporter en CSV (il arrive dans Téléchargements).
2. Lancer `python3 importer_luttes.py` : le script prend le dernier export, liste les luttes ajoutées, retirées ou modifiées, bloque si un département ou un statut est mal écrit, archive l'ancien export puis régénère la page et le site.
3. Vérifier la page (`site_services_publics/mobilisations.html`), puis publier avec `python3 importer_luttes.py --publier` (commit et envoi sur GitHub).

Une commune mal orthographiée reste au centre de son département et est signalée par le script ; un service nouveau est classé « Autre » tant qu'il n'est pas ajouté à la table `SECTEURS` de `nettoyer_mobilisations.py`.

## Mettre à jour l'observatoire

La page « L'observatoire » (`site_services_publics/observatoire.html`, **en pré-production, branche `preprod`**) est un
instantané de la veille de presse de Voix Locales. Elle n'a pas d'export à déposer : la source s'interroge en ligne.

```bash
python3 telecharger_observatoire.py && python3 nettoyer_observatoire.py \
  && python3 calculer_chiffres_observatoire.py && python3 generer_rapport_observatoire.py && python3 assembler_site.py
```

L'observatoire ne garde qu'un millier d'articles, soit une dizaine de jours : **la page n'est pas un historique**, et
tout ce qui est plus ancien que l'instantané est perdu pour elle. C'est la page « Mobilisations » qui tient la
profondeur, depuis le 1er septembre. L'unité comptée ici est un article de presse, jamais un établissement ni une
fermeture — voir EDR-028.

## Données et méthode

Les données ne sont pas versionnées dans ce dépôt (plusieurs centaines de Mo) : elles se retéléchargent depuis leurs producteurs et se placent dans `donnees_brutes/<thème>/`. La liste complète des jeux de données, avec lien direct, licence et date de téléchargement, figure sur la page « Méthode et sources » du site (`site_services_publics/methode.html`, générée à partir de `kit_presse.py`).

Producteurs : Voix Locales, relevé « Luttes locales contre les fermetures » issu de la presse locale (mobilisations, licence de réutilisation à confirmer) ; DREES (santé) ; Autorité de régulation des transports et SNCF (transports) ; Insee et La Poste (réseau postal) ; SDES, ministère chargé du logement et Cnaf (logement) ; DEPP et SIES (éducation) ; Insee, OCDE et Eurostat (comparaisons) ; Etalab (fond de carte, inclus dans `donnees_brutes/cartes/`). Licences : Licence Ouverte pour la plupart ; ODbL pour les données SNCF et une partie des données de La Poste ; CC BY 4.0 pour l'OCDE et Eurostat.

Textes et graphiques du site : licence CC BY 4.0. Auteur : Rémy Bajolet.

## Règles du projet

Les principales :

- tout chiffre publié est recalculable à partir des données sources : aucune estimation ni extrapolation ;
- les limites des données sont signalées à côté des chiffres ;
- les interprétations sont signalées comme telles (encadrés « Notre lecture ») ;
- chaque chiffre est vérifié de façon indépendante avant publication.

## État

La page « L'observatoire » (ajoutée le 27 novembre 2026) vit **en pré-production, sur la branche `preprod`** : elle
n'est ni publiée ni vérifiée de façon indépendante.

La page des mobilisations (ajoutée le 26 novembre 2026) n'a pas encore été vérifiée de façon indépendante.

Les six rapports (santé, transports, La Poste, logement, éducation, territoires) ont été vérifiés chiffre par chiffre de façon indépendante, cartes et comparaisons comprises (version du 15 novembre 2026). Ils ne retiennent que les analyses qui montrent un recul des services publics ; le contexte nécessaire à la lecture de chaque chiffre est conservé à côté de lui.
