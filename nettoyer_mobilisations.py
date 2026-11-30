"""Nettoie le relevé des luttes locales contre les fermetures de services publics (veille de presse locale).

Source : donnees_brutes/mobilisations/luttes_locales.csv (export du tableau « Luttes locales contre les fermetures »,
une ligne = une situation locale : une commune, un service, au moins un article de presse). L'export n'est jamais modifié.
Sortie : donnees_propres/mobilisations/mobilisations_propre.csv (même grain que la source, une ligne par situation).
Corrections uniquement par tables explicites (EDR-008) ; problèmes signalés dans la colonne anomalies, aucune ligne
supprimée (EDR-007). Les lignes antérieures au 1er septembre 2026 sont gardées et marquées, puis exclues du calcul.
Usage : python3 nettoyer_mobilisations.py [chemin_source]
"""
import csv
import json
import os
import re
import sys
import unicodedata

SRC = sys.argv[1] if len(sys.argv) > 1 else "donnees_brutes/mobilisations/luttes_locales.csv"
SORTIE = "donnees_propres/mobilisations/mobilisations_propre.csv"
FOND = "donnees_brutes/cartes/departements-1000m.geojson"  # code, nom et région de chaque département (Etalab)
COMMUNES = "donnees_brutes/mobilisations/communes_geo_api.json"  # communes et point central (geo.api.gouv.fr, Licence Ouverte)
DATE_DEBUT = "2026-09-01"

# Régions : code officiel géographique de l'Insee (régions en vigueur depuis 2016)
REGIONS = {
    "01": "Guadeloupe", "02": "Martinique", "03": "Guyane", "04": "La Réunion", "06": "Mayotte",
    "11": "Île-de-France", "24": "Centre-Val de Loire", "27": "Bourgogne-Franche-Comté", "28": "Normandie",
    "32": "Hauts-de-France", "44": "Grand Est", "52": "Pays de la Loire", "53": "Bretagne",
    "75": "Nouvelle-Aquitaine", "76": "Occitanie", "84": "Auvergne-Rhône-Alpes",
    "93": "Provence-Alpes-Côte d'Azur", "94": "Corse",
}

# Communes de la source à rapprocher d'une commune officielle (libellé de la source -> nom officiel), signalées en anomalie
COMMUNES_CORRIGEES = {"Saint-Étienne (agglomération)": "Saint-Étienne", "Montluçon (ou environs)": "Montluçon",
                      "Trouy (+ 2 autres)": "Trouy"}

# Situations retirées de la page à la demande de l'utilisateur (identifiant dans le lien de l'article -> motif).
# Elles restent dans le CSV propre, signalées « exclue », et sont comptées dans la section Fiabilité.
EXCLUSIONS = {
    "53802dc6-e4fb-11f1-bd4e-6f30b8f49e21": "Rennes-Châteaubriant, ligne ferroviaire : retirée après relecture (2026-11-27)",
    "1068008888612314": "Bastia, préfecture de Haute-Corse : retirée après relecture (2026-11-30)",
}

# Secteurs : regroupement des services concernés (libellé de la source -> secteur)
SECTEURS = {
    "Hôpital": "Santé", "Urgences": "Santé", "Maternité": "Santé", "Service hospitalier": "Santé",
    "Centre / cabinet médical": "Santé", "Pharmacie": "Santé", "Samu": "Santé", "Smur": "Santé",
    "Laboratoire": "Santé", "Ehpad": "Santé",
    "École": "Éducation", "Collège": "Éducation", "Lycée": "Éducation", "Fermeture de classe": "Éducation",
    "École (AESH)": "Éducation", "Collège (AESH)": "Éducation", "École (Atsem)": "Éducation",
    "Cantine": "Éducation", "Périscolaire": "Éducation", "École européenne": "Éducation",
    "Bureau de poste": "La Poste", "Plateforme postale": "La Poste", "Centre de tri postal": "La Poste",
    "Ligne ferroviaire": "Transports", "Guichet SNCF": "Transports", "Desserte TGV": "Transports",
    "Desserte ferroviaire": "Transports",
    "Arrêt de bus": "Transports", "Agence de transport": "Transports",
    "Centre de secours": "Secours et sécurité", "Commissariat": "Secours et sécurité",
    "Centre des finances publiques": "Administration et justice", "Préfecture": "Administration et justice",
    "Tribunal": "Administration et justice", "Services publics": "Administration et justice",
    "Services municipaux": "Administration et justice",
    "Crèche": "Petite enfance et social", "Centre social": "Petite enfance et social",
    "Piscine": "Culture et sport", "Médiathèque": "Culture et sport", "École de musique": "Culture et sport",
    "Cinéma": "Culture et sport", "Opéra": "Culture et sport",
    "Centre d'encaissement des chèques": "Administration et justice",
}

# Remarques de la source : motifs explicites (les remarques peuvent combiner plusieurs mentions séparées par « ; »)
# Structures signalées comme non publiques (motif -> statut juridique)
STRUCTURES = [
    (r"Structure privée|Établissement privé|Hôpital privé|École privée", "privee"),
    (r"Structure associative|Centre de santé associatif", "associative"),
]
# Fermeture évitée, repoussée, démentie ou abandonnée, ou moyens obtenus (issue affichée à côté de la situation)
ISSUES = (r"[Ff]ermeture (?:du samedi finalement )?évitée|[Ff]ermeture repoussée|[Ff]ermeture démentie|[Ff]ermeture écartée"
          r"|fermeture [^;]*abandonné|[Ss]ursis d'un an|[Mm]aintien provisoire|[Rr]allonge budgétaire obtenue|[Ii]nvestissement [^;]*obtenu")
# Commune incertaine selon la source
COMMUNE_INCERTAINE = r"[Cc]ommune[^;]*(?:à vérifier|à confirmer|à préciser)"

COLONNES = ["id", "code_departement", "departement", "code_region", "region", "commune", "service", "secteur",
            "statut", "mobilisation_reperee", "nb_articles", "premier_article", "dernier_article",
            "titre_dernier_article", "lien", "source", "remarque", "structure", "issue_signalee",
            "code_commune", "longitude", "latitude", "anomalies"]


def date_iso(v):
    """« 10/11/2026 » -> « 2026-11-10 » ; chaîne vide si invalide."""
    m = re.fullmatch(r"(\d{2})/(\d{2})/(\d{4})", v.strip())
    return f"{m.group(3)}-{m.group(2)}-{m.group(1)}" if m else ""


def cle(nom):
    """Nom de commune comparable : minuscules, sans accents, tirets et apostrophes en espaces, « St » = « Saint »."""
    s = "".join(c for c in unicodedata.normalize("NFD", nom.lower()) if unicodedata.category(c) != "Mn")
    s = re.sub(r"[-'’ ]+", " ", s).strip()
    return re.sub(r"\bste\b", "sainte", re.sub(r"\bst\b", "saint", s))


def main():
    deps = {f["properties"]["nom"]: (f["properties"]["code"], f["properties"]["region"])
            for f in json.load(open(FOND, encoding="utf-8"))["features"]}
    index = {}
    for c in json.load(open(COMMUNES, encoding="utf-8")):
        index.setdefault((c["codeDepartement"], cle(c["nom"])), []).append(c)
    lignes = list(csv.DictReader(open(SRC, encoding="utf-8-sig")))
    sortie, nb_anom = [], 0
    for i, r in enumerate(lignes, 1):
        anomalies = []
        nom_dep = r["Département"].strip()
        code, reg = deps.get(nom_dep, ("", ""))
        if not code:
            anomalies.append("departement_inconnu")
        service = r["Service concerné"].strip()
        secteur = SECTEURS.get(service, "Autre")  # service absent de la table : classé « Autre » et signalé
        if service not in SECTEURS:
            anomalies.append("secteur_inconnu")
        remarque = r["Remarque"].strip()
        if "doublon possible" in remarque.lower():
            anomalies.append("doublon_possible")
        if re.search(COMMUNE_INCERTAINE, remarque):
            anomalies.append("commune_a_verifier")
        commune = r["Commune"].strip()
        if commune in COMMUNES_CORRIGEES:
            anomalies.append("commune_rapprochee")
        trouvees = index.get((code, cle(COMMUNES_CORRIGEES.get(commune, commune))), [])
        if len(trouvees) != 1:  # commune absente, imprécise ou homonyme dans le département : non placée
            anomalies.append("commune_non_localisee")
        lieu = trouvees[0] if len(trouvees) == 1 else None
        d0, d1 = date_iso(r["Premier article"]), date_iso(r["Dernier article"])
        if not d0 or not d1:
            anomalies.append("date_invalide")
        elif d0 > d1:
            anomalies.append("dates_inversees")
        if d1 and d1 < DATE_DEBUT:
            anomalies.append("avant_periode")
        lien = r["Lien"].strip()
        if any(k in lien for k in EXCLUSIONS):
            anomalies.append("exclue")
        if not lien.startswith("http"):
            anomalies.append("lien_manquant")
        nb = r["Articles"].strip()
        if not nb.isdigit():
            anomalies.append("nb_articles_invalide")
            nb = ""
        if not r["Statut"].strip():
            anomalies.append("statut_manquant")
        nb_anom += bool(anomalies)
        sortie.append({
            "id": i, "code_departement": code, "departement": nom_dep, "code_region": reg,
            "region": REGIONS.get(reg, ""), "commune": commune, "service": service, "secteur": secteur,
            "statut": r["Statut"].strip(), "mobilisation_reperee": "oui" if r.get("Mobilisation repérée", "").strip() == "Oui" else "non",
            "nb_articles": nb, "premier_article": d0, "dernier_article": d1,
            "titre_dernier_article": r["Titre du dernier article"].strip(), "lien": lien, "source": r["Source"].strip(),
            "remarque": remarque, "structure": next((v for motif, v in STRUCTURES if re.search(motif, remarque)), ""),
            "issue_signalee": "oui" if re.search(ISSUES, remarque) else "non",
            "code_commune": lieu["code"] if lieu else "",
            "longitude": lieu["centre"]["coordinates"][0] if lieu else "",
            "latitude": lieu["centre"]["coordinates"][1] if lieu else "", "anomalies": ";".join(anomalies),
        })
    os.makedirs(os.path.dirname(SORTIE), exist_ok=True)
    with open(SORTIE, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLONNES)
        w.writeheader()
        w.writerows(sortie)
    print(f"{SORTIE} : {len(sortie)} lignes, dont {nb_anom} avec anomalie ({100 * nb_anom / len(sortie):.1f} %)")


if __name__ == "__main__":
    main()
