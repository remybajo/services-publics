"""Nettoie l'instantané de l'observatoire de la presse (Voix Locales) : un article par ligne.

Source : donnees_brutes/observatoire/articles.json (téléchargé par telecharger_observatoire.py), jamais modifié.
Sortie : donnees_propres/observatoire/observatoire_propre.csv (même grain que la source, une ligne par article).
Le thème est celui attribué par l'observatoire : le projet ne reclasse pas, il reprend et le dit (EDR-005).
Le lieu vient de l'observatoire, qui le déduit du titre de l'article : commune, département seul, ou rien.
Position des communes et des départements : mêmes référentiels que la page des mobilisations (EDR-027), pour que
la même commune tombe au même point sur les deux cartes. Problèmes signalés en anomalies, aucune ligne supprimée
(EDR-007).
Usage : python3 nettoyer_observatoire.py [chemin_source]
"""
import csv
import json
import os
import re
import sys
import unicodedata

SRC = sys.argv[1] if len(sys.argv) > 1 else "donnees_brutes/observatoire/articles.json"
SORTIE = "donnees_propres/observatoire/observatoire_propre.csv"
FOND = "donnees_brutes/cartes/departements-1000m.geojson"  # code, nom et région de chaque département (Etalab)
COMMUNES = "donnees_brutes/mobilisations/communes_geo_api.json"  # point central des communes (geo.api.gouv.fr)

# Régions : code officiel géographique de l'Insee (mêmes libellés que nettoyer_mobilisations.py)
REGIONS = {
    "01": "Guadeloupe", "02": "Martinique", "03": "Guyane", "04": "La Réunion", "06": "Mayotte",
    "11": "Île-de-France", "24": "Centre-Val de Loire", "27": "Bourgogne-Franche-Comté", "28": "Normandie",
    "32": "Hauts-de-France", "44": "Grand Est", "52": "Pays de la Loire", "53": "Bretagne",
    "75": "Nouvelle-Aquitaine", "76": "Occitanie", "84": "Auvergne-Rhône-Alpes",
    "93": "Provence-Alpes-Côte d'Azur", "94": "Corse",
}
# Les sept thèmes de l'observatoire. « hôpitaux » est sa clé pour la santé : on garde sa clé, on affiche son libellé.
THEMES = {"éducation": "Éducation", "hôpitaux": "Santé", "transports": "Transports", "logement": "Logement",
          "culture": "Culture", "justice": "Justice", "services publics": "Services publics"}
EXTRAIT_MAX = 300  # début du résumé servi par l'API, conservé pour la recherche plein texte de la page
# Presse étrangère que le filtre de l'observatoire n'écarte pas : syndications msn.com d'éditions
# suisses, belges, canadiennes ou luxembourgeoises, reconnaissables à l'adresse. Signalées, pas
# retirées (EDR-007) : la détection est partielle, et c'est à la relecture de trancher.
PRESSE_ETRANGERE = r"/fr-(?:ch|be|ca|lu)/|\.(?:ch|be|ca|lu)/"
COLONNES = ["id", "date", "theme", "theme_libelle", "titre", "lien", "source", "extrait", "niveau_lieu",
            "commune", "code_commune", "code_departement", "departement", "code_region", "region",
            "longitude", "latitude", "anomalies"]


def cle(nom):
    """Nom comparable : minuscules, sans accents, tirets et apostrophes en espaces, « St » = « Saint »."""
    s = "".join(c for c in unicodedata.normalize("NFD", nom.lower()) if unicodedata.category(c) != "Mn")
    s = re.sub(r"[-'’ ]+", " ", s).strip()
    return re.sub(r"\bste\b", "sainte", re.sub(r"\bst\b", "saint", s))


def main():
    brut = json.load(open(SRC, encoding="utf-8"))
    features = json.load(open(FOND, encoding="utf-8"))["features"]
    # Le fond contient les tracés de la petite couronne en double : le premier code rencontré suffit.
    par_code, par_nom = {}, {}
    for f in features:
        p = f["properties"]
        par_code.setdefault(p["code"], (p["nom"], p["region"]))
        par_nom.setdefault(cle(p["nom"]), (p["code"], p["nom"], p["region"]))
    index = {}
    for c in json.load(open(COMMUNES, encoding="utf-8")):
        index.setdefault((c["codeDepartement"], cle(c["nom"])), []).append(c)

    sortie, nb_anom = [], 0
    for i, a in enumerate(brut["articles"], 1):
        anomalies = []
        theme = (a.get("theme") or "").strip()
        if theme not in THEMES:
            anomalies.append("theme_inconnu")
        date = (a.get("date") or "").strip()
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", date):
            anomalies.append("date_invalide")
        lien = (a.get("url") or "").strip()
        if not lien.startswith("http"):
            anomalies.append("lien_manquant")
        if re.search(PRESSE_ETRANGERE, lien):
            anomalies.append("presse_etrangere")
        titre = (a.get("title") or "").strip()
        if not titre:
            anomalies.append("titre_manquant")

        lieu = a.get("lieu") or {}
        niveau, commune, code_com, code_dep, lon, lat = "aucun", "", "", "", "", ""
        if not lieu:
            anomalies.append("sans_lieu")  # dépêche nationale le plus souvent : le titre ne nomme aucun lieu
        elif lieu.get("precision") == "departement":
            # L'observatoire met alors le nom du DÉPARTEMENT dans « nom » et laisse « dep » vide.
            niveau = "departement"
            trouve = par_nom.get(cle(lieu.get("nom") or ""))
            if trouve:
                code_dep = trouve[0]
            else:
                anomalies.append("departement_inconnu")
            anomalies.append("lieu_departemental")  # point au centre du département, marqueur creux
        else:
            niveau = "commune"
            commune = (lieu.get("nom") or "").strip()
            code_dep = (lieu.get("dep") or "").strip()
            if code_dep not in par_code:
                anomalies.append("departement_inconnu")
            trouvees = index.get((code_dep, cle(commune)), [])
            if len(trouvees) == 1:
                code_com = trouvees[0]["code"]
                lon, lat = trouvees[0]["centre"]["coordinates"]
            else:  # commune absente du référentiel ou homonyme dans le département : placée au département
                anomalies.append("commune_non_localisee")
        if lieu.get("via") == "resume":
            anomalies.append("lieu_par_resume")  # lieu déduit du résumé et non du titre : moins sûr

        nb_anom += bool(anomalies)
        nom_dep, code_reg = par_code.get(code_dep, ("", ""))
        sortie.append({
            "id": i, "date": date, "theme": theme, "theme_libelle": THEMES.get(theme, theme),
            "titre": titre, "lien": lien, "source": (a.get("source") or "").strip(),
            "extrait": re.sub(r"\s+", " ", (a.get("content") or "")).strip()[:EXTRAIT_MAX],
            "niveau_lieu": niveau, "commune": commune, "code_commune": code_com,
            "code_departement": code_dep, "departement": nom_dep,
            "code_region": code_reg, "region": REGIONS.get(code_reg, ""),
            "longitude": lon, "latitude": lat, "anomalies": ";".join(anomalies),
        })

    os.makedirs(os.path.dirname(SORTIE), exist_ok=True)
    with open(SORTIE, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLONNES)
        w.writeheader()
        w.writerows(sortie)
    niveaux = {n: sum(x["niveau_lieu"] == n for x in sortie) for n in ("commune", "departement", "aucun")}
    print(f"{SORTIE} : {len(sortie)} articles, dont {nb_anom} avec anomalie "
          f"({100 * nb_anom / len(sortie):.1f} %) ; lieu : {niveaux['commune']} communes, "
          f"{niveaux['departement']} départements seuls, {niveaux['aucun']} sans lieu")


if __name__ == "__main__":
    main()
