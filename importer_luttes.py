"""Importe un nouvel export du tableau « Luttes locales contre les fermetures » et met à jour la page Mobilisations.

Étapes : contrôle du fichier, comparaison avec l'export actuel (luttes ajoutées, retirées, modifiées), archivage de
l'export actuel dans donnees_brutes/mobilisations/archives/, puis nettoyage, calcul, génération du rapport et du site.
Rien n'est publié sans l'option --publier (commit et envoi sur GitHub).

Usage :
  python3 importer_luttes.py                 # prend le dernier « Luttes locales*.csv » du dossier Téléchargements
  python3 importer_luttes.py chemin/vers/export.csv
  python3 importer_luttes.py --publier       # importe puis publie (commit + push)
"""
import csv
import datetime
import glob
import json
import os
import shutil
import subprocess
import sys

RACINE = os.path.dirname(os.path.abspath(__file__))
os.chdir(RACINE)
sys.path.insert(0, RACINE)  # modules du projet
from calculer_chiffres_mobilisations import STATUTS  # noqa: E402
from nettoyer_mobilisations import SECTEURS  # noqa: E402

DOSSIER = "donnees_brutes/mobilisations"
ACTUEL = os.path.join(DOSSIER, "luttes_locales.csv")
DATES = os.path.join(DOSSIER, "date_telechargement.txt")
FICHE = "donnees_propres/mobilisations/chiffres_mobilisations.json"
PROPRE = "donnees_propres/mobilisations/mobilisations_propre.csv"
COLONNES = ["Département", "Commune", "Service concerné", "Statut", "Articles", "Dernier article",
            "Titre du dernier article", "Lien", "Source", "Premier article", "Remarque"]
ETAPES = ["nettoyer_mobilisations.py", "calculer_chiffres_mobilisations.py", "generer_rapport_mobilisations.py", "assembler_site.py"]
A_PUBLIER = ["rapports/rapport_mobilisations.html", "site_services_publics"]


def arreter(message):
    print(f"\nARRÊT : {message}\nAucun fichier n'a été modifié.")
    sys.exit(1)


def lire(chemin):
    with open(chemin, encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def cle(r):
    """Identifiant d'une lutte : lien de l'article, à défaut commune + service."""
    return r["Lien"].strip() or f'{r["Département"]}|{r["Commune"]}|{r["Service concerné"]}'


def trouver_export(args):
    fichiers = [a for a in args if not a.startswith("--")]
    if fichiers:
        return fichiers[0]
    candidats = glob.glob(os.path.expanduser("~/Downloads/Luttes locales*.csv"))
    if not candidats:
        arreter("aucun fichier « Luttes locales*.csv » dans Téléchargements ; donnez le chemin du fichier.")
    return max(candidats, key=os.path.getmtime)


def controler(lignes):
    """Erreurs bloquantes et avertissements, avant toute modification."""
    manquantes = [c for c in COLONNES if c not in lignes[0]]
    if manquantes:
        arreter(f"colonnes absentes de l'export : {', '.join(manquantes)}.")
    deps = {f["properties"]["nom"] for f in json.load(open("donnees_brutes/cartes/departements-1000m.geojson", encoding="utf-8"))["features"]}
    erreurs, avert = [], []
    for i, r in enumerate(lignes, 2):  # numéro de ligne tel qu'affiché dans le tableur (ligne 1 = en-têtes)
        if r["Département"].strip() not in deps:
            erreurs.append(f"ligne {i} : département inconnu « {r['Département']} » (écrire le nom officiel, ex. « Côtes-d'Armor »)")
        if r["Statut"].strip() not in STATUTS:
            erreurs.append(f"ligne {i} : statut « {r['Statut']} » inconnu (valeurs possibles : {' ; '.join(STATUTS)})")
        if r["Service concerné"].strip() not in SECTEURS:
            avert.append(f"ligne {i} : service « {r['Service concerné']} » absent de la table SECTEURS (classé « Autre »)")
        if not r["Lien"].strip().startswith("http"):
            avert.append(f"ligne {i} : lien d'article manquant ou invalide")
        for col in ("Premier article", "Dernier article"):
            try:
                datetime.datetime.strptime(r[col].strip(), "%d/%m/%Y")
            except ValueError:
                avert.append(f"ligne {i} : date « {r[col]} » invalide dans « {col} » (format attendu JJ/MM/AAAA)")
    if erreurs:
        arreter("le fichier contient des erreurs à corriger dans le tableau :\n  - " + "\n  - ".join(erreurs))
    return avert


def comparer(anciennes, nouvelles):
    """Rapproche chaque lutte de l'export précédent : d'abord par lien d'article, puis par département + commune + service
    (une lutte dont l'article a changé est « modifiée », pas « retirée » puis « ajoutée »)."""
    def ident(r):
        return (r["Département"].strip(), r["Commune"].strip(), r["Service concerné"].strip())
    libres = list(range(len(anciennes)))  # anciennes lignes pas encore rapprochées
    paires, restantes = {}, []
    for passe, cle_ in enumerate((lambda r: r["Lien"].strip(), ident)):
        index = {}
        for k in libres:
            if cle_(anciennes[k]):
                index.setdefault(cle_(anciennes[k]), k)
        for j, r in enumerate(nouvelles):
            if j in paires or not cle_(r):
                continue
            k = index.pop(cle_(r), None)
            if k is not None:
                paires[j] = k
        libres = [k for k in libres if k not in paires.values()]
    ajout = [r for j, r in enumerate(nouvelles) if j not in paires]
    retrait = [anciennes[k] for k in libres]
    modif = [(anciennes[k], nouvelles[j]) for j, k in sorted(paires.items()) if anciennes[k] != nouvelles[j]]
    return ajout, retrait, modif


def decrire(r):
    return f'{r["Commune"]} ({r["Département"]}) · {r["Service concerné"]} · {r["Statut"]}'


def main():
    publier = "--publier" in sys.argv
    source = trouver_export(sys.argv[1:])
    print(f"Export importé : {source}")
    nouvelles = lire(source)
    if not nouvelles:
        arreter("le fichier est vide.")
    avert = controler(nouvelles)
    meme_fichier = os.path.abspath(source) == os.path.abspath(ACTUEL)
    anciennes = lire(ACTUEL) if os.path.exists(ACTUEL) else []
    ajout, retrait, modif = comparer(anciennes, nouvelles)
    print(f"\n{len(nouvelles)} luttes dans l'export ({len(anciennes)} auparavant) : "
          f"{len(ajout)} ajoutée(s), {len(retrait)} retirée(s), {len(modif)} modifiée(s).")
    for etiquette, liste in (("Ajoutée", ajout), ("Retirée", retrait)):
        for r in liste[:30]:
            print(f"  {etiquette} : {decrire(r)}")
        if len(liste) > 30:
            print(f"  … et {len(liste) - 30} autres")
    for avant, apres in modif[:30]:
        champs = [c for c in apres if avant.get(c) != apres.get(c)]
        print(f"  Modifiée : {decrire(apres)} ({', '.join(champs)})")
    if not (ajout or retrait or modif) and not meme_fichier and not publier:
        print("\nAucun changement par rapport à l'export actuel : rien à faire.")
        return
    if avert:
        print("\nAvertissements (la page est quand même mise à jour) :\n  - " + "\n  - ".join(avert))

    # Archivage de l'export actuel, puis remplacement (l'export n'est jamais modifié, seulement remplacé)
    taux_avant = None
    if os.path.exists(PROPRE):
        p = lire(PROPRE)
        taux_avant = 100 * sum(bool(x["anomalies"]) for x in p) / len(p)
    if ajout or retrait or modif:
        if anciennes and not meme_fichier:
            os.makedirs(os.path.join(DOSSIER, "archives"), exist_ok=True)
            archive = os.path.join(DOSSIER, "archives", f"luttes_locales_{datetime.datetime.now():%Y-%m-%d_%H%M%S}.csv")
            shutil.copy2(ACTUEL, archive)
            print(f"\nAncien export archivé : {archive}")
        if not meme_fichier:
            shutil.copy2(source, ACTUEL)
        autres = open(DATES, encoding="utf-8").read().splitlines()[1:] if os.path.exists(DATES) else []
        with open(DATES, "w", encoding="utf-8") as f:
            f.write("\n".join([datetime.date.today().isoformat()] + autres) + "\n")

    print()
    for etape in ETAPES:
        res = subprocess.run([sys.executable, "-I", etape], capture_output=True, text=True)
        if res.returncode:
            print(res.stdout + res.stderr)
            print(f"ARRÊT : l'étape {etape} a échoué. L'ancien export est dans {DOSSIER}/archives/ pour revenir en arrière.")
            sys.exit(1)
        print(f"  ok  {etape}")

    # Bilan et seuils d'alerte (EDR-017)
    C = json.load(open(FICHE, encoding="utf-8"))
    p = lire(PROPRE)
    taux = 100 * sum(bool(x["anomalies"]) for x in p) / len(p)
    print(f"\nPage mise à jour : {C['total']} situations, {C['nb_communes']} communes, {C['nb_departements']} départements "
          f"(articles du {C['premier_article_min']} au {C['dernier_article_max']}).")
    print(f"Lignes avec anomalie : {taux:.1f} %" + (f" (avant : {taux_avant:.1f} %)" if taux_avant is not None else ""))
    if taux > 20 or (taux_avant is not None and taux - taux_avant > 5):
        print("ALERTE : taux d'anomalies au-dessus du seuil (20 % ou +5 points) ; à regarder avant de publier.")
    non_loc = sorted({(x["commune"], x["departement"]) for x in p if "commune_non_localisee" in x["anomalies"]})
    if non_loc:
        print("Communes non placées sur la carte (affichées au centre du département) :")
        for c, dep in non_loc:
            astuce = "" if c.startswith("(") else " → vérifier l'orthographe, ou ajouter une ligne dans COMMUNES_CORRIGEES (nettoyer_mobilisations.py)"
            print(f"  - {c} ({dep}){astuce}")

    if not publier:
        print("\nAperçu : site_services_publics/mobilisations.html. Pour publier, relancer avec --publier.")
        return
    subprocess.run(["git", "add", "--"] + A_PUBLIER, check=True)
    if subprocess.run(["git", "diff", "--cached", "--quiet"]).returncode:
        subprocess.run(["git", "commit", "-q", "-m", f"Mobilisations : mise à jour du {datetime.date.today().isoformat()}"], check=True)
    subprocess.run(["git", "fetch", "-q", "origin", "main"], check=True)
    en_attente = subprocess.run(["git", "rev-list", "--count", "origin/main..HEAD"], capture_output=True, text=True, check=True).stdout.strip()
    if en_attente == "0":  # ni nouvelle mise à jour, ni commit local en attente
        print("\nRien de nouveau à publier : GitHub est déjà à jour.")
        return
    subprocess.run(["git", "push", "-q", "origin", "main"], check=True)
    print("\nPublié sur GitHub (branche main) ; le site se met à jour dans les minutes qui suivent.")


if __name__ == "__main__":
    main()
