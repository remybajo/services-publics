"""Calcule les chiffres de la page « L'observatoire » à partir de donnees_propres/observatoire/observatoire_propre.csv.

Unité publiée : un article de presse remonté par l'observatoire de Voix Locales. Jamais un établissement, jamais une
fermeture : un même sujet peut revenir sous plusieurs titres, et un titre peut annoncer une fermeture comme la
démentir. Tous les articles de l'instantané sont comptés, y compris ceux sans lieu ; les sous-totaux par lieu le
disent (EDR-005).
Sortie : donnees_propres/observatoire/chiffres_observatoire.json
Usage : python3 calculer_chiffres_observatoire.py
"""
import collections
import csv
import json

SRC = "donnees_propres/observatoire/observatoire_propre.csv"
SORTIE = "donnees_propres/observatoire/chiffres_observatoire.json"
BRUT = "donnees_brutes/observatoire/articles.json"
# Ordre d'affichage des thèmes : celui des filtres de l'observatoire. Libellés identiques à ceux
# de nettoyer_observatoire.py (« hôpitaux » est la clé de l'observatoire pour la santé).
THEMES = {"éducation": "Éducation", "hôpitaux": "Santé", "transports": "Transports", "logement": "Logement",
          "culture": "Culture", "justice": "Justice", "services publics": "Services publics"}


def compter(lignes, cle):
    return dict(collections.Counter(x[cle] for x in lignes if x[cle]).most_common())


def a(x, nom):
    return nom in x["anomalies"].split(";")


def main():
    lignes = list(csv.DictReader(open(SRC, encoding="utf-8-sig")))
    brut = json.load(open(BRUT, encoding="utf-8"))
    inconnus = {x["theme"] for x in lignes} - set(THEMES)
    assert not inconnus, f"thèmes non prévus : {inconnus}"
    dates = sorted(x["date"] for x in lignes if x["date"])
    situes = [x for x in lignes if x["code_departement"]]

    par_dep = {}
    for x in situes:
        o = par_dep.setdefault(x["code_departement"], {"departement": x["departement"], "region": x["region"],
                                                       "total": 0, "communes": set(), "themes": collections.Counter()})
        o["total"] += 1
        o["themes"][x["theme_libelle"]] += 1
        if x["code_commune"]:
            o["communes"].add(x["code_commune"])
    for o in par_dep.values():
        o["nb_communes"] = len(o.pop("communes"))
        o["theme_principal"] = ", ".join(t for t, k in o["themes"].items() if k == max(o["themes"].values()))
        o["themes"] = dict(o["themes"].most_common())

    fiche = {
        "telecharge_le": brut["telecharge_le"],
        "articles_par_theme_api": brut["par_theme"],  # ce que l'API a servi, avant dédoublonnage par adresse
        "premier_jour": dates[0],
        "dernier_jour": dates[-1],
        "nb_jours": len(set(dates)),
        "total": len(lignes),
        "par_theme": {t: sum(x["theme"] == t for x in lignes) for t in THEMES},
        "par_theme_libelle": {lib: sum(x["theme"] == t for x in lignes) for t, lib in THEMES.items()},
        "par_jour": dict(sorted(collections.Counter(x["date"] for x in lignes).items())),
        "par_region": compter(situes, "region"),
        "par_source": compter(lignes, "source"),
        "nb_sources": len({x["source"] for x in lignes if x["source"]}),
        "nb_departements": len(par_dep),
        "nb_communes": len({x["code_commune"] for x in lignes if x["code_commune"]}),
        "situes_commune": sum(x["niveau_lieu"] == "commune" for x in lignes),
        "situes_departement": sum(x["niveau_lieu"] == "departement" for x in lignes),
        "sans_lieu": sum(x["niveau_lieu"] == "aucun" for x in lignes),
        "lieu_par_resume": sum(a(x, "lieu_par_resume") for x in lignes),
        "commune_non_localisee": sum(a(x, "commune_non_localisee") for x in lignes),
        "presse_etrangere": sum(a(x, "presse_etrangere") for x in lignes),
        "par_departement": dict(sorted(par_dep.items())),
    }
    with open(SORTIE, "w", encoding="utf-8") as f:
        json.dump(fiche, f, ensure_ascii=False, indent=1)
    print(f"{SORTIE} : {fiche['total']} articles du {fiche['premier_jour']} au {fiche['dernier_jour']} "
          f"({fiche['nb_jours']} jours), {fiche['nb_departements']} départements, {fiche['nb_communes']} communes")


if __name__ == "__main__":
    main()
