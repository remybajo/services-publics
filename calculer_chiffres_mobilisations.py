"""Calcule les chiffres de la page « Mobilisations » à partir de donnees_propres/mobilisations/mobilisations_propre.csv.

Périmètre : situations dont le dernier article date du 1er septembre 2026 ou après, hors structures signalées comme
privées ou associatives par la source (comptées à part, consultables sur la page). Une situation = une commune et un
service concerné, relevés dans au moins un article de presse ; ce n'est ni un établissement ni une fermeture.
Sortie : donnees_propres/mobilisations/chiffres_mobilisations.json
Usage : python3 calculer_chiffres_mobilisations.py
"""
import collections
import csv
import json

SRC = "donnees_propres/mobilisations/mobilisations_propre.csv"
SORTIE = "donnees_propres/mobilisations/chiffres_mobilisations.json"
DATE_DEBUT = "2026-09-01"
STATUTS = ["Fermeture actée ou annoncée", "Fermeture partielle", "Menace de fermeture", "Service dégradé", "Réouverture demandée"]


def compter(lignes, cle):
    return dict(collections.Counter(x[cle] for x in lignes).most_common())


def main():
    toutes = list(csv.DictReader(open(SRC, encoding="utf-8-sig")))
    exclues = [x for x in toutes if "exclue" in x["anomalies"].split(";")]  # retirées par la table EXCLUSIONS du nettoyage
    periode = [x for x in toutes if x["dernier_article"] and x["dernier_article"] >= DATE_DEBUT and x not in exclues]
    hors_public = [x for x in periode if x["structure"]]
    p = [x for x in periode if not x["structure"]]
    inconnus = set(x["statut"] for x in p) - set(STATUTS)
    assert not inconnus, f"statuts non prévus : {inconnus}"
    par_dep = {}
    for x in p:
        o = par_dep.setdefault(x["code_departement"], {"departement": x["departement"], "region": x["region"], "total": 0,
                                                     "mobilisation": 0, "fermeture_actee": 0, "secteurs": collections.Counter()})
        o["total"] += 1
        o["mobilisation"] += x["mobilisation_reperee"] == "oui"
        o["fermeture_actee"] += x["statut"] == "Fermeture actée ou annoncée"
        o["secteurs"][x["secteur"]] += 1
    for o in par_dep.values():
        o["secteur_principal"] = ", ".join(s for s, k in o["secteurs"].items() if k == max(o["secteurs"].values()))
        o["secteurs"] = dict(o["secteurs"].most_common())
    fiche = {
        "date_debut": DATE_DEBUT,
        "premier_article_min": min(x["premier_article"] for x in periode),
        "dernier_article_max": max(x["dernier_article"] for x in periode),
        "lignes_source": len(toutes),
        "exclues_par_le_projet": len(exclues),
        "exclues_avant_periode": len(toutes) - len(periode) - len(exclues),
        "exclues_structures_non_publiques": {"total": len(hors_public), **compter(hors_public, "structure")},
        "total": len(p),
        "mobilisation_reperee": sum(x["mobilisation_reperee"] == "oui" for x in p),
        "par_statut": {s: sum(x["statut"] == s for x in p) for s in STATUTS},
        "par_secteur": compter(p, "secteur"),
        "par_service": compter(p, "service"),
        "par_region": compter(p, "region"),
        "nb_departements": len(par_dep),
        "nb_communes": len({x["code_commune"] for x in p if x["code_commune"]}),  # communes officielles distinctes (localisées)
        "nb_articles": sum(int(x["nb_articles"]) for x in p if x["nb_articles"]),
        "nb_titres_presse": len({x["source"] for x in p}),
        "issue_signalee": sum(x["issue_signalee"] == "oui" for x in p),
        "commune_a_verifier": sum("commune_a_verifier" in x["anomalies"] for x in p),
        "commune_non_localisee": sum("commune_non_localisee" in x["anomalies"] for x in p),
        "doublon_possible": sum("doublon_possible" in x["anomalies"] for x in p),
        "commune_rapprochee": sum("commune_rapprochee" in x["anomalies"] for x in p),
        "mobilisation_par_statut": {s: sum(x["statut"] == s and x["mobilisation_reperee"] == "oui" for x in p) for s in STATUTS},
        "par_departement": dict(sorted(par_dep.items())),
    }
    with open(SORTIE, "w", encoding="utf-8") as f:
        json.dump(fiche, f, ensure_ascii=False, indent=1)
    print(f"{SORTIE} : {fiche['total']} situations dans {fiche['nb_departements']} départements "
          f"({fiche['exclues_structures_non_publiques']['total']} structures non publiques à part)")


if __name__ == "__main__":
    main()
