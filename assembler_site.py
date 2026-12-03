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
    ("mobilisations.html", "rapports/rapport_mobilisations.html", "Mobilisations depuis le 1er septembre"),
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
SOMBRE = ("--bg: #12191b; --surface: #1a2427; --ink: #f4f1ea; --ink-2: #c5cdd0; --muted: #93a0a4; --grid: #2b373a; --axis: #3b484c; --ring: #324044;"
          " --s1: #5fb3b0; --s2: #e8a25a; --s3: #b08cc2; --s4: #6fa8d6; --s5: #e8bd55; --s6: #d58aaa; --dim: #566166; --accent-wash: #1d3a3b;"
          " --warn: #e0806a; --alerte: #e8a25a; --alerte-fond: #3a2a18; --sur-alerte: #12191b;"
          " --c0: #1d3a3b; --c1: #2c5c5e; --c2: #438486; --c3: #74b5b5; --c4: #b9e0dd; --c-vide: #333d41; --c-trait: #12191b;")
STYLE_MENU = """<style>
:root { """ + CLAIR + """ }
@media (prefers-color-scheme: dark) { :root:not([data-theme="light"]) { """ + SOMBRE + """ } }
:root[data-theme="dark"] { """ + SOMBRE + """ }
.carte .choix button[aria-pressed="true"], .b.st0 { color: var(--sur-alerte) !important; }
.menu-site { display: flex; flex-wrap: wrap; gap: 6px 16px; align-items: center; padding: 10px 0 14px; border-bottom: 1px solid var(--ring); margin-bottom: 8px; }
.menu-site a { font-size: 14px; font-weight: 600; color: var(--ink-2); text-decoration: none; }
.menu-site a[aria-current="page"] { color: var(--alerte, var(--ink)); text-decoration: underline; text-underline-offset: 4px; }
.encart-obs { display: grid; justify-items: center; gap: 12px; text-align: center; padding: 26px 20px; margin: 0 0 8px; border-radius: 14px; background: #1e5b5e; color: #fff; }
.encart-obs p { margin: 0; max-width: none; color: #fff; }
.encart-obs .lancement { font-size: 12px; font-weight: 700; letter-spacing: .16em; text-transform: uppercase; }
.encart-obs .titre { font-size: clamp(28px, 5vw, 40px); font-weight: 800; line-height: 1.1; letter-spacing: -.02em; }
.encart-obs .structures { font-size: 18px; font-weight: 700; line-height: 1.35; }
.encart-obs .structures span { font-weight: 400; }
.encart-obs .structures b { color: #f0a552; }
.encart-obs .logos { display: inline-flex; align-items: center; gap: 18px; padding: 12px 22px; border-radius: 14px; background: #fff; color: #4a5565; font-size: 18px; font-weight: 600; }
.encart-obs .logos img { display: block; width: auto; max-width: 170px; }
.encart-obs .logos .vl { height: 42px; }
.encart-obs .logos .nsp-logo { height: 62px; }
@media print { .encart-obs { -webkit-print-color-adjust: exact; print-color-adjust: exact; } }
.menu-site .marque { color: var(--ink); margin-right: 8px; }
.cartes { display: grid; grid-template-columns: repeat(auto-fit, minmax(260px, 1fr)); gap: 16px; }
.carte { display: grid; gap: 8px; align-content: start; padding: 18px; border-radius: 12px; background: var(--surface); border: 1px solid var(--ring); color: var(--ink); text-decoration: none; }
.carte:hover { border-color: var(--ink-2); }
.carte .eyebrow { font-size: 13px; }
.carte strong { font-size: 18px; line-height: 1.3; }
.carte span:last-child { font-size: 13px; color: var(--ink-2); }
</style>"""


# Encart commun : l'observatoire est porté par les deux structures (logos dans ressources/)
ENCART = """<div class="encart-obs" role="note" aria-label="L'Observatoire">
  <p class="lancement">Lancement décembre 2026</p>
  <p class="titre">L'Observatoire</p>
  <p class="structures"><span>de</span> Voix Locales <b>&amp;</b> du Collectif nos services publics</p>
  <div class="logos"><img class="vl" src="logo-voix-locales.svg" alt="Voix Locales"><span aria-hidden="true">&amp;</span><img class="nsp-logo" src="logo-nos-services-publics.svg" alt="Collectif nos services publics"></div>
</div>"""
RESSOURCES = ["favicon.ico", "logo-voix-locales.svg", "logo-nos-services-publics.svg"]


def menu(courante):
    def lien(f, lib, classe=""):
        actif = ' aria-current="page"' if f == courante else ""
        return f'<a{classe} href="{f}"{actif}>{lib}</a>'
    liens = ([lien("index.html", "Services publics", ' class="marque"')] + [lien(f, lib) for f, _, lib in PAGES]
             + [lien("presse.html", "Presse"), lien("methode.html", "Méthode")])
    return '<nav class="menu-site" aria-label="Thèmes">' + "".join(liens) + "</nav>" + ENCART


def ajouter_menu(html, fichier, titre="", description=""):
    """Menu commun, balises de partage, pied d'identification et lien de téléchargement du tableau départemental."""
    html = html.replace("</head>", K.meta_partage(fichier, titre, description) + "\n" + STYLE_MENU + "\n" + K.STYLE_PIED + "\n</head>", 1)
    html = html.replace('<div class="wrap">', '<div class="wrap">' + menu(fichier), 1)
    if K.tableau_csv(html):
        lien = f'<p class="telecharger"><a href="donnees/{fichier[:-5]}_departements.csv" download>Télécharger le tableau (CSV)</a></p>'
        html = html.replace('<div class="tbl"><table id="tdep">', lien + '<div class="tbl"><table id="tdep">', 1)
    i = html.rindex("</div>\n</body>")
    return html[:i] + K.pied() + "\n" + html[i:]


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
            f.write(ajouter_menu(html, fichier, titre, description))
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
        f.write(accueil)
    print("index.html <- page d'accueil")
    # Pages d'accompagnement, fichiers de partage et de référencement
    autres = {"presse.html": K.page_presse, "methode.html": K.page_methode, "corrections.html": K.page_corrections}
    for nom, fonction in autres.items():
        t = re.sub(r"<title>.*?</title>", f"<title>{dict(zip(autres, ('Dossier de presse', 'Méthode et sources', 'Corrections')))[nom]} · Services publics</title>", tete_site)
        t += K.meta_partage(nom, "Services publics : " + dict(zip(autres, ("dossier de presse", "méthode et sources", "corrections")))[nom], "Chiffres sur les services publics en France, avec leur source, leur période et leurs limites.") + STYLE_MENU
        with open(os.path.join(SORTIE, nom), "w", encoding="utf-8") as f:
            f.write(fonction(t, menu(nom)))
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
