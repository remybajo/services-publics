"""Télécharge l'observatoire de la presse de Voix Locales dans donnees_brutes/observatoire/.

L'observatoire (voixlocales.fr/actu) agrège des remontées de presse sur les services publics menacés. Son API
publique `GET /api/articles` plafonne à 300 articles par appel : on interroge donc chaque thème séparément, ce qui
donne accès à tout ce qu'elle sert (un article porte un seul thème). L'instantané est écrit tel quel, jamais
retouché (EDR-004) ; `nettoyer_observatoire.py` s'en charge ensuite.

Sorties : donnees_brutes/observatoire/articles.json, date_telechargement.txt
Usage : python3 telecharger_observatoire.py
"""
import datetime
import json
import os
import ssl
import sys
import urllib.parse
import urllib.request

BASE = "https://voixlocales.fr/api/articles"
# Les sept thèmes de l'observatoire, dans l'ordre de ses propres filtres.
THEMES = ["éducation", "hôpitaux", "transports", "logement", "culture", "justice", "services publics"]
LIMITE = 300  # plafond de l'API : au-delà, elle renvoie quand même 300 articles
DOSSIER = "donnees_brutes/observatoire"
SORTIE = os.path.join(DOSSIER, "articles.json")
DATE = os.path.join(DOSSIER, "date_telechargement.txt")
AGENT = "services-publics/1.0 (veille des services publics)"
DELAI = 30
# Le Python de python.org n'a pas de certificats racine avant l'exécution de son
# « Install Certificates.command » : la vérification échoue alors sur tout site en https.
# Le trousseau du système en fournit un, utilisé en repli. Aucune dépendance ajoutée
# (EDR-009), et la vérification du certificat reste active dans les deux cas.
CERTS_SYSTEME = "/etc/ssl/cert.pem"


def contexte():
    try:
        c = ssl.create_default_context()
        if c.cert_store_stats()["x509_ca"]:
            return c
    except Exception:
        pass
    if os.path.exists(CERTS_SYSTEME):
        print(f"  (certificats pris dans {CERTS_SYSTEME} : Python n'en a aucun)")
        return ssl.create_default_context(cafile=CERTS_SYSTEME)
    return ssl.create_default_context()


CTX = None


def lire(theme):
    """Un appel par thème. Renvoie la liste d'articles, ou lève une exception explicite."""
    global CTX
    if CTX is None:
        CTX = contexte()
    url = f"{BASE}?theme={urllib.parse.quote(theme)}&limit={LIMITE}&cb={int(datetime.datetime.now().timestamp())}"
    req = urllib.request.Request(url, headers={"User-Agent": AGENT, "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=DELAI, context=CTX) as r:
        return json.loads(r.read().decode("utf-8")).get("articles", [])


def main():
    os.makedirs(DOSSIER, exist_ok=True)
    vus, par_theme = {}, {}
    for theme in THEMES:
        try:
            articles = lire(theme)
        except Exception as e:  # un thème qui échoue ne doit pas faire perdre les autres
            print(f"  {theme} : ÉCHEC ({type(e).__name__} : {e})", file=sys.stderr)
            par_theme[theme] = None
            continue
        neufs = sum(1 for a in articles if a.get("url") not in vus)
        for a in articles:
            if a.get("url"):
                vus[a["url"]] = a  # dédoublonnage par adresse : un article reclassé peut remonter deux fois
        par_theme[theme] = len(articles)
        print(f"  {theme} : {len(articles)} articles, {neufs} nouveaux")
    manques = [t for t, v in par_theme.items() if v is None]
    if manques:
        print(f"ATTENTION : {len(manques)} thème(s) non téléchargé(s) : {', '.join(manques)}", file=sys.stderr)
    if not vus:
        sys.exit("aucun article téléchargé : rien n'est écrit, l'instantané précédent est conservé")
    articles = sorted(vus.values(), key=lambda a: (a.get("date") or "", a.get("title") or ""), reverse=True)
    with open(SORTIE, "w", encoding="utf-8") as f:
        json.dump({"telecharge_le": datetime.date.today().isoformat(), "par_theme": par_theme,
                   "articles": articles}, f, ensure_ascii=False, indent=1)
    with open(DATE, "w", encoding="utf-8") as f:
        f.write(datetime.date.today().isoformat() + "\n")
        f.write(f"Source : {BASE} (observatoire de Voix Locales), un appel par thème, {LIMITE} articles au plus par appel.\n")
    dates = [a["date"] for a in articles if a.get("date")]
    print(f"{SORTIE} : {len(articles)} articles du {min(dates)} au {max(dates)}")


if __name__ == "__main__":
    main()
