"""Génère rapport_observatoire.html : carte et liste filtrables des remontées de presse de l'observatoire.

Chiffres : donnees_propres/observatoire/chiffres_observatoire.json (EDR-005) ; articles et liens :
donnees_propres/observatoire/observatoire_propre.csv. Carte, filtres et liste reprennent la page des mobilisations
(même fond de carte, mêmes styles, même façon de grouper les points par commune) : seule l'unité change, un article
de presse au lieu d'une situation suivie.
Usage : python3 generer_rapport_observatoire.py [--brouillon]
"""
import csv
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # modules du projet
from graphiques_svg import STYLE_MILITANT, alleger_limites, barres_h, lecture, limite, n, section  # noqa: E402
from cartes_svg import FOND, HAUT_CARTE, LARG, STYLE_CARTE, _fond, projeter_point  # noqa: E402

FICHE = "donnees_propres/observatoire/chiffres_observatoire.json"
LISTE = "donnees_propres/observatoire/observatoire_propre.csv"
MODELE_STYLE = "rapport_lots.html"
SORTIE = "rapports/rapport_observatoire.html"
BROUILLON = "--brouillon" in sys.argv
MOIS = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre", "décembre"]

C = json.load(open(FICHE, encoding="utf-8"))
LIGNES = list(csv.DictReader(open(LISTE, encoding="utf-8-sig")))
T = C["total"]
# Thèmes dans l'ordre des filtres de l'observatoire, avec le libellé affiché.
THEMES = [("éducation", "Éducation"), ("hôpitaux", "Santé"), ("transports", "Transports"), ("logement", "Logement"),
          ("culture", "Culture"), ("justice", "Justice"), ("services publics", "Services publics")]
CLES = [k for k, _ in THEMES]
LIBS = [lib for _, lib in THEMES]
# Couleurs reprises de la carte des mobilisations, thème par thème (clair, sombre).
COULEURS = {"Éducation": ("#7b4fd6", "#a283ef"), "Santé": ("#d9453f", "#ff6b63"), "Transports": ("#1f9e89", "#3cc2a9"),
            "Logement": ("#d49a00", "#f2bd2c"), "Culture": ("#8a6d3b", "#c4a06a"), "Justice": ("#2a78d6", "#5a9cf0"),
            "Services publics": ("#5f6673", "#a4abb6")}


def jour(iso):
    """« 2026-11-26 » -> « 26 novembre 2026 »."""
    a, m, j = iso.split("-")
    return f"{int(j)}{'er' if j == '01' else ''} {MOIS[int(m) - 1]} {a}"


def part(k):
    return f"{round(100 * k / T)}&nbsp;%"


# --- Données pour la carte et la liste (aucun chiffre publié calculé côté navigateur, hors comptage des filtres) -----
traces, cadres, noms = _fond()
region_dep = {f["properties"]["code"]: f["properties"]["region"] for f in json.load(open(FOND, encoding="utf-8"))["features"]}
regions = {x["code_region"]: x["region"] for x in LIGNES if x["code_region"]}
NIVEAUX = {"commune": 0, "departement": 1, "aucun": 2}


def point(x):
    """Position sur la carte : centre de la commune. None quand la commune n'est pas connue (placée au département)."""
    if not x["longitude"]:
        return None
    return [round(v, 1) for v in projeter_point(x["code_departement"], float(x["longitude"]), float(x["latitude"]))]


def anom(x, nom):
    return int(nom in x["anomalies"].split(";"))


donnees = {
    "s": [[x["code_departement"], x["commune"], CLES.index(x["theme"]), x["date"], x["titre"], x["lien"], x["source"],
           x["extrait"], NIVEAUX[x["niveau_lieu"]], point(x), x["code_commune"] or ("d" + x["code_departement"] if x["code_departement"] else ""),
           anom(x, "presse_etrangere"), anom(x, "lieu_par_resume")] for x in
          sorted(LIGNES, key=lambda x: (x["date"], x["titre"]), reverse=True)],
    "d": {c: [noms[c], region_dep.get(c, "")] for c, _, _ in traces},
    "r": dict(sorted(regions.items(), key=lambda kv: kv[1])),
    "th": LIBS,
}
# Pas d'encadré de la petite couronne : le zoom le remplace, et les points y seraient en double
chemins = "".join(f'<path class="dep" data-c="{c}" d="{d_}"/>' for c, d_, z in traces if not z)
boites = "".join(f'<rect class="encadre" x="{x}" y="{y}" width="{w}" height="{h}" rx="4" fill="none" style="stroke:var(--ring)"/>'
                 f'<text x="{x + w / 2}" y="{y + h - 5}" text-anchor="middle" font-size="9" style="fill:var(--muted)">{lib}</text>'
                 for x, y, w, h, lib in cadres if lib != "Petite couronne")
STYLE_COULEURS = ("<style>\n:root { " + " ".join(f"--se{i}: {COULEURS[s][0]};" for i, s in enumerate(LIBS)) + " }\n"
                  + "@media (prefers-color-scheme: dark) { :root:not([data-theme=\"light\"]) { "
                  + " ".join(f"--se{i}: {COULEURS[s][1]};" for i, s in enumerate(LIBS)) + " } }\n"
                  + ":root[data-theme=\"dark\"] { " + " ".join(f"--se{i}: {COULEURS[s][1]};" for i, s in enumerate(LIBS)) + " }\n"
                  + "".join(f".mob-carte .pts .se{i}, .pastille.se{i} {{ fill: var(--se{i}); background: var(--se{i}); }}\n" for i in range(len(LIBS)))
                  + "</style>")
EPINGLE = "M0 0C-1.2-3.2-5-5.6-5-9.4A5 5 0 0 1 5-9.4C5-5.6 1.2-3.2 0 0Z"  # épingle de 5 px de rayon, pointe en (0, 0)

explorateur = f"""
<section id="carte" class="explorateur">
  <h2>La carte des remontées de presse</h2>
  <p>Chaque point est une commune où un article a été remonté ces {C['nb_jours']} derniers jours. Touchez un point pour lire les articles, un département pour le sélectionner ; filtrez par région, thème ou mot-clé. Les {n(C['sans_lieu'])} articles dont le titre ne nomme aucun lieu ne peuvent pas être placés : ils restent dans la liste, jamais sur la carte.</p>
  <div class="filtres">
    <div class="listes">
      <label>Région <select id="f-region"><option value="">Toutes les régions</option></select></label>
      <label>Département <select id="f-dep"><option value="">Tous les départements</option></select></label>
      <label>Commune, titre ou mot-clé <input id="f-texte" type="search" placeholder="Rechercher…"></label>
    </div>
    <fieldset><legend>Thèmes</legend><div class="puces" id="f-themes"></div></fieldset>
    <div class="cases">
      <label><input type="checkbox" id="f-situes"> N'afficher que les {n(T - C['sans_lieu'])} articles situés</label>
      <button type="button" id="f-raz">Tout réinitialiser</button>
    </div>
  </div>
  <p class="compte" id="compte" role="status"></p>
  <p class="telecharger"><a href="donnees/observatoire_articles.csv" download>Télécharger la liste complète des articles (CSV)</a></p>
  <div class="vue">
    <div class="carte mob-carte">
      <div class="cadre">
        <svg viewBox="0 0 {LARG} {HAUT_CARTE}" role="img" aria-label="Carte des communes où un article a été remonté">{boites}<g class="deps">{chemins}</g><g class="pts"></g></svg>
        <div class="zoom" role="group" aria-label="Zoom"><button type="button" id="z-plus" aria-label="Zoomer">+</button><button type="button" id="z-moins" aria-label="Dézoomer">−</button><button type="button" id="z-raz" aria-label="Vue d'ensemble">⟲</button></div>
        <div class="bulle" role="status"></div>
      </div>
      <div class="legende-pts">
        <span><svg viewBox="-6 -12 12 13"><path d="{EPINGLE}" class="leg-ep"/></svg>une commune (couleur : thème le plus cité)</span>
        <span><svg viewBox="-7 -15 14 16"><path d="{EPINGLE}" class="leg-ep" transform="scale(1.4)"/><text y="-7.5" text-anchor="middle" font-size="7" font-weight="700" fill="#fff">3</text></svg>nombre d'articles dans la commune</span>
        <span><svg viewBox="-6 -12 12 13"><path d="{EPINGLE}" class="leg-creux"/></svg>département seul (article sans commune nommée)</span>
      </div>
      <p class="limite">La densité des points dépend de la couverture par la presse locale et de ce que l'observatoire a collecté : une zone sans point n'est pas une zone sans recul de service public.</p>
    </div>
    <div class="liste-sit"><div id="choix-commune"></div><div id="liste"></div><button type="button" id="plus" hidden>Afficher plus</button></div>
  </div>
</section>"""

JS = """
<script>
(function () {
  var D = __DONNEES__, EP = '__EPINGLE__', NS = 'http://www.w3.org/2000/svg';
  var $ = function (id) { return document.getElementById(id); };
  var svg = document.querySelector('.mob-carte svg'), bulle = document.querySelector('.mob-carte .bulle'),
      cadre = document.querySelector('.mob-carte .cadre'), deps = svg.querySelectorAll('path.dep'), calque = svg.querySelector('.pts');
  var VB0 = svg.getAttribute('viewBox').split(' ').map(Number), vb = VB0.slice(), PAS = 30, montre = PAS;
  var etat = { region: '', dep: '', commune: '', th: {}, situes: false, q: '' };
  D.th.forEach(function (_, i) { etat.th[i] = true; });
  var MOIS = ['janv.', 'févr.', 'mars', 'avr.', 'mai', 'juin', 'juil.', 'août', 'sept.', 'oct.', 'nov.', 'déc.'];
  function date(iso) { var p = iso.split('-'); return (+p[2]) + ' ' + MOIS[+p[1] - 1] + ' ' + p[0]; }
  function norm(t) { return t.toLowerCase().normalize('NFD').replace(/[\\u0300-\\u036f]/g, ''); }
  function el(tag, cls, txt) { var e = document.createElement(tag); if (cls) e.className = cls; if (txt != null) e.textContent = txt; return e; }
  function sel(tag, attrs) { var e = document.createElementNS(NS, tag); for (var k in attrs) e.setAttribute(k, attrs[k]); return e; }
  // Articles situés au seul département : placés au centre du département (tracé de métropole ou encadré d'outre-mer)
  var centres = {};
  Array.prototype.forEach.call(deps, function (p) { if (!p.dataset.z) { var b = p.getBBox(); centres[p.dataset.c] = [b.x + b.width / 2, b.y + b.height / 2]; } });
  D.s.forEach(function (s) { if (!s[9] && s[8] === 1) { s[9] = centres[s[0]]; s.creux = true; } });
  function garde(s, sauf) {
    if (etat.situes && s[8] === 2) return false;
    if (sauf !== 'th' && !etat.th[s[2]]) return false;
    if (sauf !== 'geo') {
      if (etat.commune && s[10] !== etat.commune) return false;
      if (etat.dep && s[0] !== etat.dep) return false;
      if (!etat.dep && etat.region && (!s[0] || D.d[s[0]][1] !== etat.region)) return false;
    }
    if (etat.q) { var t = norm(s[1] + ' ' + s[4] + ' ' + s[6] + ' ' + s[7] + ' ' + (s[0] ? D.d[s[0]][0] : '')); if (t.indexOf(etat.q) < 0) return false; }
    return true;
  }
  // Listes déroulantes et puces
  Object.keys(D.r).forEach(function (r) { var o = el('option', '', D.r[r]); o.value = r; $('f-region').appendChild(o); });
  function remplirDeps() {
    var s = $('f-dep'); s.length = 1;
    Object.keys(D.d).filter(function (c) { return !etat.region || D.d[c][1] === etat.region; })
      .sort(function (a, b) { return a.localeCompare(b); })
      .forEach(function (c) { var o = el('option', '', c + ' · ' + D.d[c][0]); o.value = c; s.appendChild(o); });
    s.value = etat.dep;
  }
  function puces(id, libs, cle, pastille) {
    libs.forEach(function (l, i) {
      var b = el('button'); b.type = 'button'; b.dataset.i = i; b.setAttribute('aria-pressed', 'true');
      if (pastille) b.appendChild(el('i', 'pastille se' + i));
      b.appendChild(el('span', '', l)); b.appendChild(el('span', 'n', ''));
      b.addEventListener('click', function () { etat[cle][i] = !etat[cle][i]; montre = PAS; maj(); });
      $(id).appendChild(b);
    });
  }
  puces('f-themes', D.th, 'th', true);
  // Zoom et déplacement (viewBox)
  function appliquer() { svg.setAttribute('viewBox', vb.join(' ')); dessiner(); }
  function zoom(f) {
    var w = Math.min(VB0[2], Math.max(VB0[2] / 12, vb[2] * f)), h = w * VB0[3] / VB0[2];
    var cx = vb[0] + vb[2] / 2, cy = vb[1] + vb[3] / 2;
    vb = w >= VB0[2] ? VB0.slice() : [cx - w / 2, cy - h / 2, w, h];
    appliquer();
  }
  function cadrerRegion() {
    if (!etat.region) { vb = VB0.slice(); appliquer(); return; }
    var x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9;
    Array.prototype.forEach.call(deps, function (p) {
      if (p.dataset.z || D.d[p.dataset.c][1] !== etat.region) return;
      var b = p.getBBox(); x0 = Math.min(x0, b.x); y0 = Math.min(y0, b.y); x1 = Math.max(x1, b.x + b.width); y1 = Math.max(y1, b.y + b.height);
    });
    var m = Math.max(x1 - x0, y1 - y0) * 0.08 + 4, w = x1 - x0 + 2 * m, h = y1 - y0 + 2 * m, r = VB0[2] / VB0[3];
    if (w / h < r) w = h * r; else h = w / r;  // garder les proportions du cadre
    vb = [(x0 + x1 - w) / 2, (y0 + y1 - h) / 2, w, h]; appliquer();
  }
  $('z-plus').addEventListener('click', function () { zoom(0.6); });
  $('z-moins').addEventListener('click', function () { zoom(1 / 0.6); });
  $('z-raz').addEventListener('click', function () { vb = VB0.slice(); appliquer(); });
  var glisse = null, aGlisse = false;
  svg.addEventListener('pointerdown', function (e) { aGlisse = false; if (vb[2] < VB0[2]) glisse = [e.clientX, e.clientY, vb[0], vb[1]]; });
  window.addEventListener('pointermove', function (e) {
    if (!glisse) return;
    var k = vb[2] / svg.getBoundingClientRect().width, dx = e.clientX - glisse[0], dy = e.clientY - glisse[1];
    if (Math.abs(dx) + Math.abs(dy) > 4) aGlisse = true;
    if (aGlisse) { vb[0] = glisse[2] - dx * k; vb[1] = glisse[3] - dy * k; svg.setAttribute('viewBox', vb.join(' ')); bulle.style.display = 'none'; }
  });
  window.addEventListener('pointerup', function () { glisse = null; });
  // Points : une épingle par commune, couleur du thème le plus cité, nombre d'articles
  var visibles = [];
  function dessiner() {
    while (calque.firstChild) calque.removeChild(calque.firstChild);
    var k = vb[2] / VB0[2], groupes = {}, ordre = [];
    visibles.forEach(function (s) { if (!s[9]) return; if (!groupes[s[10]]) { groupes[s[10]] = []; ordre.push(s[10]); } groupes[s[10]].push(s); });
    ordre.sort(function (a, b) { return groupes[a][0][9][1] - groupes[b][0][9][1]; });
    ordre.forEach(function (cle) {
      var g = groupes[cle], s0 = g[0], x = s0[9][0], y = s0[9][1], nb = g.length, cpt = {}, plus = 0, th = 0;
      g.forEach(function (s) { cpt[s[2]] = (cpt[s[2]] || 0) + 1; if (cpt[s[2]] > plus) { plus = cpt[s[2]]; th = s[2]; } });
      var grp = sel('g', { 'class': 'pt se' + th + (s0.creux ? ' creux' : '') + (etat.commune === cle ? ' actif' : ''), transform: 'translate(' + x + ' ' + y + ') scale(' + k + ')', tabindex: '0' });
      grp.setAttribute('aria-label', (s0.creux ? D.d[s0[0]][0] + ', département seul' : s0[1]) + ', ' + nb + ' article' + (nb > 1 ? 's' : ''));
      var e = 1.2 + (nb > 1 ? 0.25 + Math.sqrt(nb) * 0.15 : 0);
      grp.appendChild(sel('path', { d: EP, transform: 'scale(' + e + ')' }));
      if (nb > 1) { var t = sel('text', { y: -9.4 * e, 'text-anchor': 'middle', 'dominant-baseline': 'central', 'font-size': 6.5 }); t.textContent = nb; grp.appendChild(t); }
      grp.addEventListener('pointermove', function (ev) { if (!aGlisse) montrerPoint(g, ev); });
      grp.addEventListener('pointerleave', function () { bulle.style.display = 'none'; });
      grp.addEventListener('click', function (ev) { ev.stopPropagation(); if (aGlisse) return; choisirCommune(cle); });
      grp.addEventListener('keydown', function (ev) { if (ev.key === 'Enter' || ev.key === ' ') { ev.preventDefault(); choisirCommune(cle); } });
      calque.appendChild(grp);
    });
  }
  function choisirCommune(cle) {
    etat.commune = etat.commune === cle ? '' : cle; montre = PAS; maj();
    if (etat.commune && window.matchMedia('(max-width: 820px)').matches) $('choix-commune').scrollIntoView({ behavior: 'smooth', block: 'start' });
  }
  function placer(e) {
    var r = cadre.getBoundingClientRect();
    bulle.style.display = 'block';
    bulle.style.left = Math.max(0, Math.min(e.clientX - r.left + 12, r.width - bulle.offsetWidth - 4)) + 'px';
    bulle.style.top = Math.max(0, Math.min(e.clientY - r.top + 12, r.height - bulle.offsetHeight - 4)) + 'px';
  }
  function montrerPoint(g, e) {
    bulle.innerHTML = '';
    bulle.appendChild(el('strong', '', (g[0].creux ? D.d[g[0][0]][0] + ' (département)' : g[0][1] + ' (' + D.d[g[0][0]][0] + ')')));
    g.slice(0, 4).forEach(function (s) { bulle.appendChild(el('div', '', date(s[3]) + ' · ' + D.th[s[2]])); });
    if (g.length > 4) bulle.appendChild(el('div', '', '+ ' + (g.length - 4) + ' autre' + (g.length > 5 ? 's' : '')));
    placer(e);
  }
  function maj() {
    visibles = D.s.filter(function (s) { return garde(s, 'geo'); });
    Array.prototype.forEach.call(deps, function (p) {
      var c = p.dataset.c;
      p.setAttribute('class', 'dep' + (etat.region && D.d[c][1] !== etat.region ? ' hors' : '') + (etat.dep === c ? ' sel' : ''));
    });
    dessiner();
    // Comptes affichés sur les puces (avec les autres filtres)
    var k = {}; D.s.forEach(function (s) { if (garde(s, 'th')) k[s[2]] = (k[s[2]] || 0) + 1; });
    Array.prototype.forEach.call($('f-themes').children, function (b) {
      b.setAttribute('aria-pressed', etat.th[b.dataset.i] ? 'true' : 'false');
      b.querySelector('.n').textContent = ' ' + (k[b.dataset.i] || 0);
    });
    var l = D.s.filter(function (s) { return garde(s); });
    var sc = etat.commune && D.s.filter(function (s) { return s[10] === etat.commune; })[0];
    var lieu = sc ? (sc.creux ? D.d[sc[0]][0] + ', département seul' : sc[1] + ', ' + D.d[sc[0]][0]) : etat.dep ? D.d[etat.dep][0] : (etat.region ? D.r[etat.region] : 'France entière');
    $('compte').textContent = l.length + ' article' + (l.length > 1 ? 's' : '') + ' · ' + lieu;
    var cc = $('choix-commune'); cc.innerHTML = '';
    if (etat.commune && sc) {
      var bc = el('button', 'puce-commune', (sc.creux ? D.d[sc[0]][0] + ', département seul' : sc[1]) + '  ✕'); bc.type = 'button';
      bc.setAttribute('aria-label', 'Retirer le filtre sur la commune');
      bc.addEventListener('click', function () { etat.commune = ''; maj(); }); cc.appendChild(bc);
    }
    var liste = $('liste'); liste.innerHTML = '';
    l.slice(0, montre).forEach(function (s) {
      var art = el('article', 'sit');
      var t = el('div', 'sit-tete'); t.appendChild(el('i', 'pastille se' + s[2]));
      t.appendChild(el('strong', '', s[8] === 0 ? s[1] : s[8] === 1 ? D.d[s[0]][0] : 'Sans lieu'));
      if (s[0]) t.appendChild(el('span', '', D.d[s[0]][0] + ' (' + s[0] + ')'));
      art.appendChild(t);
      var b = el('div', 'badges');
      b.appendChild(el('span', 'b th' + s[2], D.th[s[2]]));
      if (s[8] === 1) b.appendChild(el('span', 'b', 'département seul'));
      if (s[8] === 2) b.appendChild(el('span', 'b', 'aucun lieu dans le titre'));
      if (s[12]) b.appendChild(el('span', 'b', 'lieu déduit du résumé'));
      if (s[11]) b.appendChild(el('span', 'b alerte', 'presse hors de France ?'));
      art.appendChild(b);
      if (/^https?:\\/\\//.test(s[5])) { var lien = el('a', 'titre', s[4]); lien.href = s[5]; lien.target = '_blank'; lien.rel = 'noopener noreferrer'; art.appendChild(lien); }
      else art.appendChild(el('p', 'titre', s[4]));
      if (s[7]) art.appendChild(el('p', 'extrait', s[7]));
      art.appendChild(el('p', 'meta', s[6] + ' · ' + date(s[3])));
      liste.appendChild(art);
    });
    if (!l.length) liste.appendChild(el('p', 'vide', 'Aucun article ne correspond à ces filtres.'));
    $('plus').hidden = l.length <= montre;
    $('plus').textContent = 'Afficher ' + Math.min(PAS, l.length - montre) + ' articles de plus (' + (l.length - montre) + ' restants)';
  }
  $('plus').addEventListener('click', function () { montre += PAS; maj(); });
  $('f-region').addEventListener('change', function (e) { etat.region = e.target.value; etat.dep = ''; etat.commune = ''; remplirDeps(); cadrerRegion(); montre = PAS; maj(); });
  $('f-dep').addEventListener('change', function (e) {
    etat.dep = e.target.value; etat.commune = '';
    if (etat.dep && etat.region !== D.d[etat.dep][1]) { etat.region = D.d[etat.dep][1]; $('f-region').value = etat.region; remplirDeps(); cadrerRegion(); }
    montre = PAS; maj();
  });
  $('f-texte').addEventListener('input', function (e) { etat.q = norm(e.target.value.trim()); montre = PAS; maj(); });
  $('f-situes').addEventListener('change', function (e) { etat.situes = e.target.checked; montre = PAS; maj(); });
  $('f-raz').addEventListener('click', function () {
    etat.region = ''; etat.dep = ''; etat.commune = ''; etat.situes = false; etat.q = '';
    D.th.forEach(function (_, i) { etat.th[i] = true; });
    $('f-region').value = ''; $('f-texte').value = ''; $('f-situes').checked = false;
    remplirDeps(); cadrerRegion(); montre = PAS; maj();
  });
  Array.prototype.forEach.call(deps, function (p) {
    p.addEventListener('pointermove', function (e) {
      if (aGlisse) return;
      var c = p.dataset.c, k = visibles.filter(function (s) { return s[0] === c; }).length;
      bulle.innerHTML = ''; bulle.appendChild(el('strong', '', D.d[c][0]));
      bulle.appendChild(el('div', '', k ? k + ' article' + (k > 1 ? 's' : '') + ' remonté' + (k > 1 ? 's' : '') : 'aucun article remonté'));
      placer(e);
    });
    p.addEventListener('pointerleave', function () { bulle.style.display = 'none'; });
    p.addEventListener('click', function () {
      if (aGlisse) return;
      var c = p.dataset.c;
      etat.dep = etat.dep === c ? '' : c; etat.commune = '';
      if (etat.dep && etat.region !== D.d[c][1]) { etat.region = D.d[c][1]; $('f-region').value = etat.region; cadrerRegion(); }
      remplirDeps(); montre = PAS; maj();
    });
  });
  remplirDeps(); maj();
})();
</script>"""
explorateur += (JS.replace("__EPINGLE__", EPINGLE)
                .replace("__DONNEES__", json.dumps(donnees, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")))

# --- Sections fixes ----------------------------------------------------------------------------------------
TH = C["par_theme_libelle"]
top = sorted(TH.items(), key=lambda kv: -kv[1])
g_th = barres_h(top, n, "Articles remontés par thème")
s_th = section("0", "Quels thèmes", f"{top[0][0]}, {top[1][0]} et {top[2][0].lower()} : {part(sum(v for _, v in top[:3]))} des articles",
               g_th, f"""
  <p class="take">Sur {n(T)} articles remontés en {C['nb_jours']} jours, <strong>{n(top[0][1])}</strong> relèvent du thème « {top[0][0].lower()} », {n(top[1][1])} de « {top[1][0].lower()} » et {n(top[2][1])} de « {top[2][0].lower()} ».</p>
  {limite("le thème est celui attribué par l'observatoire, à partir du titre de l'article ; le projet ne le recalcule pas. « Services publics » est son thème par défaut, le plus large : il rassemble ce qui ne relève d'aucun des six autres.")}""")

reg = list(C["par_region"].items())
g_reg = barres_h(reg[:12], n, "Articles situés, par région", couleur="var(--alerte)")
s_reg = section("0", "Où", f"{reg[0][0]} arrive en tête avec {n(reg[0][1])} articles situés", g_reg, f"""
  <p class="take">{n(T - C['sans_lieu'])} articles sur {n(T)} portent un lieu reconnaissable dans leur titre, répartis sur <strong>{n(C['nb_departements'])} départements</strong> et {n(C['nb_communes'])} communes.</p>
  <p>{n(C['sans_lieu'])} articles ({part(C['sans_lieu'])}) ne nomment aucun lieu : ce sont le plus souvent des dépêches nationales.</p>
  {limite("un classement de régions par nombre d'articles mesure d'abord l'activité de la presse locale et ce que l'observatoire en a collecté, pas l'état des services publics. Les pages Santé, Transports, La Poste, Logement et Éducation de ce site le mesurent, elles, sur des données publiques.")}""")

lect = lecture(
    "Cette page ne compte pas des fermetures : elle compte des articles. Sa valeur est ailleurs — elle montre, "
    f"jour après jour, que la perte d'un service de proximité fait l'actualité dans {n(C['nb_departements'])} départements à la fois, et elle "
    "donne le lien vers chaque article pour aller vérifier. Elle complète la page des mobilisations, qui suit des "
    "situations dans le temps depuis le 1er septembre, là où l'observatoire ne garde que les jours récents.")

# Tableau « Votre département »
lignes_tab = "".join(
    f'<tr><td data-v="{c}">{c}</td><td data-v="{o["departement"]}">{o["departement"]}</td><td data-v="{o["region"]}">{o["region"]}</td>'
    f'<td class="num" data-v="{o["total"]}">{o["total"]}</td>'
    f'<td class="num" data-v="{o["nb_communes"]}">{o["nb_communes"]}</td><td data-v="{o["theme_principal"]}">{o["theme_principal"]}</td></tr>'
    for c, o in C["par_departement"].items())
tableau = f"""
<section id="departements">
  <h3>0 · Votre département</h3>
  <h2>Les articles remontés, département par département</h2>
  <p>Cliquez sur un en-tête pour trier ; tapez un nom ou un numéro pour filtrer. Seuls les {n(C['nb_departements'])} départements où au moins un article a été remonté figurent dans le tableau.</p>
  <input id="filtre" type="search" placeholder="Rechercher un département…" aria-label="Rechercher un département">
  <div class="tbl"><table id="tdep">
    <thead><tr><th>N°</th><th>Département</th><th>Région</th><th class="num">Articles remontés</th><th class="num">Communes citées</th><th>Thème le plus cité</th></tr></thead>
    <tbody>{lignes_tab}</tbody>
  </table></div>
  <p><strong>Source :</strong> observatoire de Voix Locales, instantané du {jour(C['telecharge_le'])}, articles du {jour(C['premier_jour'])} au {jour(C['dernier_jour'])}.</p>
</section>
<script>
(function () {{
  var t = document.getElementById('tdep'), corps = t.tBodies[0], sens = {{}};
  Array.prototype.forEach.call(t.tHead.rows[0].cells, function (th, i) {{
    th.style.cursor = 'pointer';
    th.addEventListener('click', function () {{
      sens[i] = !sens[i];
      var l = Array.prototype.slice.call(corps.rows);
      l.sort(function (a, b) {{
        var x = a.cells[i].dataset.v, y = b.cells[i].dataset.v, nx = parseFloat(x), ny = parseFloat(y);
        var r = (!isNaN(nx) && !isNaN(ny) && i > 2) ? nx - ny : x.localeCompare(y, 'fr');
        return sens[i] ? r : -r;
      }});
      l.forEach(function (r) {{ corps.appendChild(r); }});
    }});
  }});
  document.getElementById('filtre').addEventListener('input', function (e) {{
    var q = e.target.value.toLowerCase();
    Array.prototype.forEach.call(corps.rows, function (r) {{ r.style.display = r.textContent.toLowerCase().indexOf(q) >= 0 ? '' : 'none'; }});
  }});
}})();
</script>"""

ligne_etr = (f"""    <tr><td>Presse hors de France</td><td>{n(C['presse_etrangere'])} articles dont l'adresse porte une édition suisse, belge, canadienne ou luxembourgeoise</td><td>Signalés dans la liste, pas retirés : la détection est partielle, c'est à la relecture de trancher</td></tr>""" if C["presse_etrangere"] else "")
fiab = f"""
<section id="fiabilite">
  <h3>0 · Fiabilité</h3>
  <h2>Ce qu'il faut garder en tête</h2>
  <div class="tbl"><table>
    <tr><th>Donnée</th><th>Limite</th><th>Conséquence</th></tr>
    <tr><td>Profondeur</td><td>L'observatoire ne garde qu'un millier d'articles, soit {C['nb_jours']} jours ici ({jour(C['premier_jour'])} au {jour(C['dernier_jour'])})</td><td>Ce n'est pas un historique : cette page est une photographie, à refaire pour la mettre à jour</td></tr>
    <tr><td>Unité</td><td>Un article de presse, pas un établissement ni une fermeture ; un même sujet peut revenir sous plusieurs titres, chez plusieurs titres de presse</td><td>Le total ne se lit jamais comme un nombre de services fermés</td></tr>
    <tr><td>Sélection</td><td>Choix des articles, thème et lieu faits par l'observatoire à partir du titre ; le projet reprend sa sortie sans la refiltrer</td><td>Des articles hors sujet peuvent subsister ; chaque ligne renvoie à son article pour être vérifiée</td></tr>
    <tr><td>Lieu</td><td>{n(C['sans_lieu'])} articles sans lieu, {n(C['situes_departement'])} situés au seul département, {n(C['lieu_par_resume'])} dont le lieu est déduit du résumé et non du titre</td><td>Sans lieu : absents de la carte, présents dans la liste. Département seul : point au centre, marqueur creux. Lieu déduit du résumé : signalé dans la liste</td></tr>
{ligne_etr}
    <tr><td>Couverture</td><td>{n(C['nb_sources'])} sites de presse, collecte par moteur de recherche d'actualités</td><td>Non exhaustive et inégale selon les territoires : une zone sans point n'est pas une zone sans recul</td></tr>
  </table></div>
</section>"""

sources = f"""
<section>
  <h3>Sources</h3>
  <p>Observatoire de la presse de <a href="https://voixlocales.fr/actu" target="_blank" rel="noopener noreferrer">Voix Locales</a> (association La Boussole), interrogé par son API publique <code>/api/articles</code> ; instantané du {jour(C['telecharge_le'])}, {n(T)} articles parus du {jour(C['premier_jour'])} au {jour(C['dernier_jour'])}. Chaque ligne renvoie à l'article de presse qui la rapporte : c'est la source à consulter pour la vérifier. Licence de réutilisation du relevé à confirmer (À_CONFIRMER). Contours des départements : Etalab, contours administratifs 2024 ; position des communes : point central fourni par l'API Découpage administratif (geo.api.gouv.fr) ; Licence Ouverte.</p>
  <p>Calculs rejouables : <code>telecharger_observatoire.py</code>, <code>nettoyer_observatoire.py</code>, <code>calculer_chiffres_observatoire.py</code> puis <code>generer_rapport_observatoire.py</code>.</p>
</section>"""

bandeau = ('<div class="take" style="border-color:var(--warn)"><strong>Brouillon en cours de vérification</strong> : '
           'chiffres non encore validés de façon indépendante, ne pas diffuser.</div>') if BROUILLON else ""
tuiles = f"""
  <div class="tiles">
    <div class="tile"><div class="v">{n(T)}</div><div class="l">articles remontés en {C['nb_jours']} jours, du {jour(C['premier_jour'])} au {jour(C['dernier_jour'])}</div></div>
    <div class="tile"><div class="v">{n(C['nb_sources'])}</div><div class="l">sites de presse différents</div></div>
    <div class="tile"><div class="v">{n(C['nb_departements'])}</div><div class="l">départements touchés, et {n(C['nb_communes'])} communes nommées</div></div>
    <div class="tile"><div class="v">{n(top[0][1])}</div><div class="l">articles sur le thème « {top[0][0].lower()} », le plus cité</div></div>
  </div>"""
entete = f"""
<header>
  <div class="eyebrow">L'observatoire · veille de presse en continu</div>
  <h1>En {C['nb_jours']} jours, la presse a publié {n(T)} articles sur des services publics menacés, fermés ou dégradés, dans {n(C['nb_departements'])} départements</h1>
  <p class="lead">L'observatoire de Voix Locales suit la presse en continu et classe ce qu'il trouve en sept thèmes. Cette page en est une photographie : la carte et la liste ci-dessous donnent les {n(T)} articles de l'instantané du {jour(C['telecharge_le'])}, avec un lien vers chacun. À la différence de la page des mobilisations, qui suit des situations depuis le 1er septembre, l'observatoire ne garde que les jours récents.</p>
  {bandeau}
  {tuiles}
</header>"""

corps = s_th + s_reg + lect + tableau + fiab
corps = corps.replace("<p><strong>Limite", '<p class="limite"><strong>Limite')
compteur = iter(range(1, 100))
corps = re.sub(r"<h3>\d+ · ", lambda _: f"<h3>{next(compteur)} · ", corps)
corps = alleger_limites(corps)
sommaire = ('<nav class="sommaire" aria-label="Sommaire"><a href="#carte">La carte</a><a href="#departements">Votre département</a>'
            '<a href="#fiabilite">Fiabilité</a></nav>')

# Styles de l'explorateur : repris de generer_rapport_mobilisations.py, à l'identique, pour que les deux
# cartes se ressemblent trait pour trait. Recopiés et non partagés : factoriser demanderait de toucher à
# une page déjà vérifiée (EDR-027), ce qu'une page en pré-production ne justifie pas. À mettre en commun
# dans cartes_svg.py si cette page est conservée.
STYLE_SUPPL = """<style>
.sommaire { display: flex; flex-wrap: wrap; gap: 8px; }
.sommaire a { font-size: 14px; font-weight: 600; color: var(--ink); text-decoration: none; padding: 6px 12px; border-radius: 99px; background: var(--accent-wash); }
#filtre { font: inherit; padding: 10px 14px; border-radius: 8px; border: 1px solid var(--ring); background: var(--surface); color: var(--ink); width: 100%; max-width: 360px; }
.explorateur { display: grid; gap: 14px; }
.filtres { display: grid; gap: 12px; padding: 16px; border-radius: 12px; background: var(--surface); border: 1px solid var(--ring); }
.filtres .listes { display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 10px; }
.filtres label { display: grid; gap: 4px; font-size: 13px; font-weight: 600; color: var(--ink-2); }
.filtres select, .filtres input[type=search] { font: inherit; font-size: 15px; padding: 8px 10px; border-radius: 8px; border: 1px solid var(--ring); background: var(--bg); color: var(--ink); min-width: 0; }
.filtres fieldset { border: 0; margin: 0; padding: 0; display: grid; gap: 6px; }
.filtres legend { font-size: 13px; font-weight: 600; color: var(--ink-2); padding: 0; margin-bottom: 6px; }
.puces { display: flex; flex-wrap: wrap; gap: 6px; }
.puces button { font: inherit; font-size: 13px; font-weight: 600; padding: 5px 11px; border-radius: 99px; border: 1px solid var(--ring); background: var(--bg); color: var(--muted); cursor: pointer; text-decoration: line-through; }
.puces button[aria-pressed="true"] { background: var(--ink); border-color: var(--ink); color: var(--bg); text-decoration: none; }
.puces button .n { font-weight: 400; opacity: .8; }
.filtres .cases { display: flex; flex-wrap: wrap; gap: 8px 20px; align-items: center; }
.filtres .cases label { display: flex; gap: 6px; align-items: center; font-weight: 400; font-size: 14px; color: var(--ink); }
#f-raz, #plus { font: inherit; font-size: 13px; font-weight: 600; padding: 6px 12px; border-radius: 8px; border: 1px solid var(--ring); background: var(--bg); color: var(--ink); cursor: pointer; }
.compte { font-weight: 700; font-size: 17px; margin: 0; }
.vue { display: grid; grid-template-columns: minmax(0, 1.15fr) minmax(0, 1fr); gap: 20px; align-items: start; }
.mob-carte { position: sticky; top: 12px; }
.mob-carte .cadre { border-radius: 12px; background: var(--surface); border: 1px solid var(--ring); overflow: hidden; }
.mob-carte svg { cursor: grab; }
.mob-carte path.dep { fill: var(--grid); stroke: var(--surface); stroke-width: .7; vector-effect: non-scaling-stroke; }
.mob-carte path.dep:hover { fill: var(--axis); stroke: var(--surface); stroke-width: .7; }
.mob-carte path.dep.hors { opacity: .35; }
.mob-carte path.dep.sel { fill: var(--axis); stroke: var(--ink); stroke-width: 1.6; }
.mob-carte .pts .pt { cursor: pointer; }
.mob-carte .pts .pt circle, .mob-carte .pts .pt path { stroke: var(--surface); stroke-width: 1; fill: inherit; }
.mob-carte .pts .pt text { fill: #fff; font-weight: 700; pointer-events: none; }
.mob-carte .pts .pt.creux circle, .mob-carte .pts .pt.creux path { fill: var(--surface); stroke: var(--ink-2); stroke-dasharray: 1.5 1; }
.mob-carte .pts .pt.creux text { fill: var(--ink); }
.mob-carte .pts .pt:hover circle, .mob-carte .pts .pt:hover path, .mob-carte .pts .pt.actif circle, .mob-carte .pts .pt.actif path, .mob-carte .pts .pt:focus circle, .mob-carte .pts .pt:focus path { stroke: var(--ink); stroke-width: 1.8; }
.mob-carte .pts .pt:focus { outline: none; }
.mob-carte .zoom { position: absolute; top: 10px; right: 10px; display: grid; gap: 4px; }
.mob-carte .zoom button { width: 32px; height: 32px; font: inherit; font-size: 18px; font-weight: 700; line-height: 1; border-radius: 6px; border: 1px solid var(--ring); background: var(--surface); color: var(--ink); cursor: pointer; }
.legende-pts { display: flex; flex-wrap: wrap; gap: 4px 14px; font-size: 12px; color: var(--ink-2); }
.legende-pts span { display: inline-flex; gap: 5px; align-items: center; }
.mob-carte .legende-pts svg { width: 14px; height: 14px; display: inline-block; overflow: visible; }
.leg-ep, .leg-pt { fill: var(--ink-2); stroke: var(--surface); }
.leg-creux { fill: var(--surface); stroke: var(--ink-2); stroke-dasharray: 1.5 1; }
.pastille { display: inline-block; width: 10px; height: 10px; border-radius: 50%; flex: none; }
.puces button .pastille { margin-right: 5px; vertical-align: 0; }
.puce-commune { font: inherit; font-size: 14px; font-weight: 700; padding: 6px 12px; border-radius: 99px; border: 0; background: var(--ink); color: var(--bg); cursor: pointer; }
.sit-tete .pastille { align-self: center; }
.mob-carte .limite { font-size: 13px; color: var(--ink-2); margin: 0; }
.liste-sit { display: grid; gap: 10px; max-height: 820px; overflow-y: auto; padding-right: 4px; }
#liste { display: grid; gap: 10px; }
.sit { display: grid; gap: 6px; padding: 12px 14px; border-radius: 10px; background: var(--surface); border: 1px solid var(--ring); }
.sit-tete { display: flex; flex-wrap: wrap; gap: 4px 10px; align-items: baseline; }
.sit-tete span { font-size: 13px; color: var(--ink-2); }
.badges { display: flex; flex-wrap: wrap; gap: 5px; }
.b { font-size: 12px; font-weight: 600; padding: 2px 8px; border-radius: 99px; background: var(--bg); border: 1px solid var(--ring); color: var(--ink-2); }
.b.alerte { border-color: var(--alerte); color: var(--alerte); }
.sit .titre { font-weight: 600; line-height: 1.35; color: var(--s1); margin: 0; }
.sit .extrait { font-size: 13px; color: var(--ink-2); margin: 0; }
.sit .meta, .vide { font-size: 13px; color: var(--ink-2); margin: 0; }
@media (max-width: 820px) { .vue { grid-template-columns: minmax(0, 1fr); } .mob-carte { position: static; } .liste-sit { max-height: none; overflow: visible; } }
@media (max-width: 720px) { .row { grid-template-columns: minmax(0, 1fr); } .tiles { grid-template-columns: repeat(2, minmax(0, 1fr)); } }
a { color: var(--s1); }
</style>"""

modele = open(MODELE_STYLE, encoding="utf-8").read()
tete = re.search(r"(?s)^.*?</style>", modele).group(0)
tete = re.sub(r'<link[^>]*fonts\.(?:googleapis|gstatic)\.com[^>]*>\s*', "", tete)
tete = re.sub(r"<title>.*?</title>", "<title>L'observatoire</title>", tete)
html = ('<!doctype html>\n<html lang="fr">\n<head>\n<meta charset="utf-8">\n'
        '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
        + tete + "\n" + STYLE_MILITANT + "\n" + STYLE_CARTE + "\n" + STYLE_SUPPL + "\n" + STYLE_COULEURS + "\n</head>\n<body>\n<div class=\"wrap\">"
        + entete + explorateur + sommaire + corps + sources + "\n</div>\n</body>\n</html>\n")
os.makedirs(os.path.dirname(SORTIE), exist_ok=True)
with open(SORTIE, "w", encoding="utf-8") as f:
    f.write(html)
print(f"{SORTIE} généré ({len(html) // 1024} Ko, {len(LIGNES)} articles dans la liste){' — BROUILLON' if BROUILLON else ''}")
