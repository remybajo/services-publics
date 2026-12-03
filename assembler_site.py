"""Assemble le site site_services_publics/ à partir des rapports validés (rapport_*.html).

Ajoute à chaque rapport un menu commun et crée une page d'accueil qui reprend le surtitre et le titre de chaque rapport.
Aucun chiffre n'est ajouté ni modifié : seuls la navigation et la page d'accueil sont produites (EDR-005).
Usage : python3 assembler_site.py
"""
import os
import re
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # modules du projet
import kit_presse as K  # noqa: E402

SORTIE = "site_services_publics"
# Ordre du menu : (fichier publié, rapport source, libellé du menu)
PAGES = [
    ("mobilisations.html", "rapports/rapport_mobilisations.html", "Mobilisations"),
    ("sante.html", "rapports/rapport_sante.html", "Santé"),
    ("transports.html", "rapports/rapport_transports.html", "Transports"),
    ("poste.html", "rapports/rapport_poste.html", "La Poste"),
    ("logement.html", "rapports/rapport_logement.html", "Logement"),
    ("education.html", "rapports/rapport_education.html", "Éducation"),
    ("territoires.html", "rapports/rapport_territoires.html", "Territoires"),
]
# Palette de Voix Locales (theme.css du site), appliquée à toutes les pages après les styles des rapports
CLAIR = ("--bg: #f7f4ee; --surface: #ffffff; --ink: #1f2a2e; --ink-2: #566169; --muted: #646e74; --grid: #e9e4da; --axis: #c9c2b5; --ring: #e3ddd2;"
         " --s1: #1e5b5e; --s2: #d9822b; --s3: #7a4e8c; --s4: #2f6f9f; --s5: #e0a526; --s6: #b5577f; --dim: #b9b3a8; --accent-wash: #dcebea;"
         " --warn: #c8553d; --alerte: #a05a18; --alerte-fond: #fbf0e2; --sur-alerte: #ffffff;"
         " --c0: #dcebea; --c1: #a9cbcb; --c2: #6fa3a5; --c3: #3a7a7d; --c4: #174749; --c-vide: #dfdad0; --c-trait: #ffffff;")
STYLE_MENU = """<style>
:root { color-scheme: light; """ + CLAIR + """ }
.carte .choix button[aria-pressed="true"], .b.st0 { color: var(--sur-alerte) !important; }
.menu-site { display: flex; flex-wrap: wrap; gap: 4px 14px; align-items: center; padding: 6px 0 10px; border-bottom: 1px solid var(--ring); }
.menu-site a { font-size: 14px; font-weight: 600; color: var(--ink-2); text-decoration: none; }
.menu-site a[aria-current="page"] { color: var(--alerte, var(--ink)); text-decoration: underline; text-underline-offset: 4px; }
.encart-obs { display: flex; flex-wrap: wrap; align-items: center; gap: 10px 16px; padding: 10px 14px; border-radius: 12px; background: #1e5b5e; color: #fff; }
.encart-obs p { margin: 0; max-width: none; color: #fff; }
.encart-obs .texte { display: grid; gap: 1px; flex: 1 1 240px; }
.encart-obs .titre { font-size: 18px; font-weight: 800; line-height: 1.2; letter-spacing: -.01em; }
.encart-obs .structures { font-size: 14px; line-height: 1.35; }
.encart-obs .structures b { color: #f0a552; }
.encart-obs .lancement { font-size: 11px; font-weight: 700; letter-spacing: .1em; text-transform: uppercase; opacity: .9; }
.encart-obs .logos { display: inline-flex; align-items: center; gap: 10px; padding: 5px 10px; border-radius: 9px; background: #fff; color: #4a5565; font-size: 14px; font-weight: 600; }
.encart-obs .logos img { display: block; width: auto; }
.encart-obs .logos .vl { height: 26px; }
.encart-obs .logos .nsp-logo { height: 36px; }
@media print { .encart-obs { -webkit-print-color-adjust: exact; print-color-adjust: exact; } }
/* Mise en page resserrée : titres courts, moins de vide, parties discrètes */
.wrap { padding-block: 20px 56px; gap: 34px; }
.entete-site { display: grid; gap: 8px; }
header { gap: 10px; max-width: none; }
h1 { font-size: clamp(25px, 3.2vw, 36px); line-height: 1.15; max-width: 30ch; }
h2 { font-size: 21px; line-height: 1.25; max-width: 46ch; }
.lead { font-size: 16px; line-height: 1.5; max-width: 80ch; }
.tiles { margin-top: 6px; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); }
.tile { padding: 14px 16px; align-content: start; }
.tile .v { font-size: 28px; }
.tile .l { font-size: 13px; line-height: 1.4; }
section { gap: 12px; }
.row { gap: 24px; }
.partie { border-top: 1px solid var(--ring); padding-top: 14px; gap: 2px; margin-bottom: -14px; }
.partie .lead { display: none; }
.dates-donnees { max-width: 95ch; }
@media (max-width: 720px) {
  .wrap { padding-inline: 16px; gap: 28px; }
  .menu-site { flex-wrap: nowrap; overflow-x: auto; scrollbar-width: none; }
  .menu-site a { white-space: nowrap; }
  .tiles { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .tile .v { font-size: 23px; }
}
.menu-site .retour { color: var(--s1); }
.menu-site .retour:hover { text-decoration: underline; text-underline-offset: 4px; }
.menu-site .marque { color: var(--ink); }
.cartes { display: grid; grid-template-columns: repeat(auto-fit, minmax(260px, 1fr)); gap: 16px; }
.carte { display: grid; gap: 8px; align-content: start; padding: 18px; border-radius: 12px; background: var(--surface); border: 1px solid var(--ring); color: var(--ink); text-decoration: none; }
.carte:hover { border-color: var(--ink-2); }
.carte .eyebrow { font-size: 13px; }
.carte strong { font-size: 18px; line-height: 1.3; }
.carte span:last-child { font-size: 13px; color: var(--ink-2); }
</style>"""


VOIX_LOCALES = "https://voixlocales.fr/"
# Encart commun : l'observatoire est porté par les deux structures (logos dans ressources/)
ENCART = """<div class="encart-obs" role="note" aria-label="L'Observatoire">
  <div class="logos"><a href="https://voixlocales.fr/"><img class="vl" src="logo-voix-locales.svg" alt="Voix Locales"></a><span aria-hidden="true">&amp;</span><img class="nsp-logo" src="logo-nos-services-publics.svg" alt="Collectif nos services publics"></div>
  <div class="texte"><p class="titre">L'Observatoire</p><p class="structures">de <strong>Voix Locales</strong> <b>&amp;</b> du <strong>Collectif nos services publics</strong></p></div>
  <p class="lancement">Lancement décembre 2026</p>
</div>"""
# Sur mobile, le menu défile : l'onglet courant est amené à l'écran
SCRIPT_MENU = """<script>(function () { var m = document.querySelector('.menu-site'), a = m && m.querySelector('[aria-current]'); if (a) m.scrollLeft = a.offsetLeft - m.offsetLeft - 60; })();</script>"""
RESSOURCES = ["favicon.ico", "logo-voix-locales.svg", "logo-nos-services-publics.svg"]


def menu(courante):
    def lien(f, lib, classe=""):
        actif = ' aria-current="page"' if f == courante else ""
        return f'<a{classe} href="{f}"{actif}>{lib}</a>'
    liens = ([f'<a class="retour" href="{VOIX_LOCALES}">← Voix Locales</a>']
             + [lien("index.html", "Services publics", ' class="marque"')] + [lien(f, lib) for f, _, lib in PAGES]
             + [lien("presse.html", "Presse"), lien("methode.html", "Méthode")])
    return '<div class="entete-site">' + ENCART + '<nav class="menu-site" aria-label="Thèmes">' + "".join(liens) + "</nav>" + SCRIPT_MENU + "</div>"


def ajouter_menu(html, fichier, titre="", description=""):
    """Menu commun, balises de partage, pied d'identification et lien de téléchargement du tableau départemental."""
    html = html.replace("</head>", K.meta_partage(fichier, titre, description) + "\n" + STYLE_MENU + "\n" + K.STYLE_PIED + "\n</head>", 1)
    html = html.replace('<div class="wrap">', '<div class="wrap">' + menu(fichier), 1)
    if K.tableau_csv(html):
        lien = f'<p class="telecharger"><a href="donnees/{fichier[:-5]}_departements.csv" download>Télécharger le tableau (CSV)</a></p>'
        html = html.replace('<div class="tbl"><table id="tdep">', lien + '<div class="tbl"><table id="tdep">', 1)
    i = html.rindex("</div>\n</body>")
    return html[:i] + K.pied() + "\n" + html[i:]


def clair(html):
    """Impose le thème clair (les styles des rapports prévoient un mode sombre, retiré du site)."""
    assert '<html lang="fr">' in html
    return html.replace('<html lang="fr">', '<html lang="fr" data-theme="light">', 1)


def texte(motif, html):
    m = re.search(motif, html, re.S)
    return re.sub(r"<[^>]+>", "", m.group(1)).strip() if m else ""


def main():
    os.makedirs(SORTIE, exist_ok=True)
    cartes = []
    os.makedirs(os.path.join(SORTIE, "donnees"), exist_ok=True)
    for fichier, source, libelle in PAGES:
        html = open(source, encoding="utf-8").read()
        titre = f"{libelle} : {texte(r'<h1>(.*?)</h1>', html)}"
        description = texte(r'<p class="lead">(.*?)</p>', html)[:200]
        with open(os.path.join(SORTIE, fichier), "w", encoding="utf-8") as f:
            f.write(clair(ajouter_menu(html, fichier, titre, description)))
        tab = K.tableau_csv(html)
        if tab:
            with open(os.path.join(SORTIE, "donnees", f"{fichier[:-5]}_departements.csv"), "w", encoding="utf-8", newline="") as f:
                f.write(tab)
        cartes.append(f'<a class="carte" href="{fichier}"><span class="eyebrow">{libelle}</span>'
                      f'<strong>{texte(r"<h1>(.*?)</h1>", html)}</strong>'
                      f'<span>{texte(r"<header>\s*<div class=.eyebrow.>(.*?)</div>", html)}</span></a>')
        print(f"{fichier} <- {source}")
    # Liste complète des situations de la page Mobilisations (même contenu que la liste filtrable de la page)
    with open("donnees_propres/mobilisations/mobilisations_propre.csv", encoding="utf-8-sig") as src, \
            open(os.path.join(SORTIE, "donnees", "mobilisations_situations.csv"), "w", encoding="utf-8-sig", newline="") as f:
        f.write(src.read())
    # Page d'accueil : en-tête et styles du rapport santé, titre et contenu propres
    modele = open("rapports/rapport_sante.html", encoding="utf-8").read()
    tete = modele[:modele.index("</head>")]
    tete = re.sub(r"<title>.*?</title>", "<title>Services publics</title>", tete)
    tete_site = tete + K.STYLE_PIED + "\n"
    accueil = (tete + K.meta_partage("index.html", "Services publics : ce que disent les chiffres publics", "Les mobilisations locales depuis le 1er septembre, puis santé, transports, La Poste, logement, éducation : rapports chiffrés à partir de données publiques, avec cartes par département.") + "\n" + STYLE_MENU + K.STYLE_PIED + "\n</head>\n<body>\n<div class=\"wrap\">" + menu("index.html") + """
<header>
  <div class="eyebrow">Services publics · données publiques</div>
  <h1>Services publics : ce que disent les chiffres publics</h1>
  <p class="lead">Les luttes locales contre les fermetures relevées dans la presse depuis le 1er septembre, avec un lien vers chaque article ; puis santé, transports, La Poste, logement, éducation et leur croisement par département : six rapports construits uniquement à partir de données publiques. Chaque chiffre peut être recalculé ou vérifié à la source.</p>
</header>
<section>
  <div class="cartes">""" + "".join(cartes) + """</div>
</section>
""" + K.pied() + """
</div>
</body>
</html>
""")
    with open(os.path.join(SORTIE, "index.html"), "w", encoding="utf-8") as f:
        f.write(clair(accueil))
    print("index.html <- page d'accueil")
    # Pages d'accompagnement, fichiers de partage et de référencement
    autres = {"presse.html": K.page_presse, "methode.html": K.page_methode, "corrections.html": K.page_corrections}
    for nom, fonction in autres.items():
        t = re.sub(r"<title>.*?</title>", f"<title>{dict(zip(autres, ('Dossier de presse', 'Méthode et sources', 'Corrections')))[nom]} · Services publics</title>", tete_site)
        t += K.meta_partage(nom, "Services publics : " + dict(zip(autres, ("dossier de presse", "méthode et sources", "corrections")))[nom], "Chiffres sur les services publics en France, avec leur source, leur période et leurs limites.") + STYLE_MENU
        with open(os.path.join(SORTIE, nom), "w", encoding="utf-8") as f:
            f.write(clair(fonction(t, menu(nom))))
    fichiers = {"robots.txt": K.robots(), "sitemap.xml": K.sitemap(["index.html"] + [p for p, _, _ in PAGES] + list(autres))}
    for nom, contenu in fichiers.items():
        with open(os.path.join(SORTIE, nom), "w", encoding="utf-8") as f:
            f.write(contenu)
    # Tant que l'indexation est bloquée : en-tête noindex aussi sur les fichiers (CSV, images)
    entetes = os.path.join(SORTIE, "_headers")
    with open(entetes, "w", encoding="utf-8") as f:
        f.write("" if K.INDEXATION else "/*\n  X-Robots-Tag: noindex, nofollow\n")
    for nom in RESSOURCES:
        shutil.copyfile(os.path.join("ressources", nom), os.path.join(SORTIE, nom))
    print("presse, méthode, corrections, robots.txt, sitemap.xml, favicon et logos")


if __name__ == "__main__":
    main()
