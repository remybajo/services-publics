"""Génère rapport_mobilisations.html : carte et liste filtrables des luttes locales contre les fermetures depuis le 1er septembre.

Chiffres : donnees_propres/mobilisations/chiffres_mobilisations.json (EDR-005) ; liste des situations et liens vers les
articles : donnees_propres/mobilisations/mobilisations_propre.csv. Fond de carte partagé avec les autres rapports (cartes_svg).
Usage : python3 generer_rapport_mobilisations.py [--brouillon]
"""
import csv
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # modules du projet
from graphiques_svg import STYLE_MILITANT, alleger_limites, barres_h, d, lecture, limite, n, section  # noqa: E402
from cartes_svg import FOND, HAUT_CARTE, LARG, STYLE_CARTE, _fond, projeter_point  # noqa: E402

FICHE = "donnees_propres/mobilisations/chiffres_mobilisations.json"
LISTE = "donnees_propres/mobilisations/mobilisations_propre.csv"
MODELE_STYLE = "rapport_lots.html"
SORTIE = "rapports/rapport_mobilisations.html"
BROUILLON = "--brouillon" in sys.argv
MOIS = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre", "décembre"]

C = json.load(open(FICHE, encoding="utf-8"))
LIGNES = [x for x in csv.DictReader(open(LISTE, encoding="utf-8-sig")) if x["dernier_article"] >= C["date_debut"]]
T, ST, SE = C["total"], C["par_statut"], C["par_secteur"]
NP = C["exclues_structures_non_publiques"]


def jour(iso):
    """« 2026-11-26 » -> « 26 novembre 2026 »."""
    a, m, j = iso.split("-")
    return f"{int(j)}{'er' if j == '01' else ''} {MOIS[int(m) - 1]} {a}"


def part(k):
    return d(100 * k / T, 0) + "&nbsp;%"


# --- Données pour la carte et la liste (aucun chiffre publié calculé côté navigateur, hors comptage des filtres) -----
traces, cadres, noms = _fond()
region_dep = {f["properties"]["code"]: f["properties"]["region"] for f in json.load(open(FOND, encoding="utf-8"))["features"]}
regions = {}
for x in LIGNES:
    regions[x["code_region"]] = x["region"]
SECTEURS = list(SE)
STATUTS = [s for s in ST if ST[s] or any(x["statut"] == s for x in LIGNES)]
# Couleur de chaque secteur sur la carte (clair, sombre)
COULEURS = {"Santé": ("#d9453f", "#ff6b63"), "La Poste": ("#d49a00", "#f2bd2c"), "Éducation": ("#7b4fd6", "#a283ef"),
            "Secours et sécurité": ("#2a78d6", "#5a9cf0"), "Transports": ("#1f9e89", "#3cc2a9"),
            "Administration et justice": ("#5f6673", "#a4abb6"), "Petite enfance et social": ("#c2417a", "#e86fa5"),
            "Culture et sport": ("#8a6d3b", "#c4a06a")}
assert set(SECTEURS) <= set(COULEURS), set(SECTEURS) - set(COULEURS)


def point(x):
    """Position du point sur la carte : centre de la commune ; None si la commune n'est pas localisée."""
    if not x["longitude"]:
        return None
    return [round(v, 1) for v in projeter_point(x["code_departement"], float(x["longitude"]), float(x["latitude"]))]


donnees = {
    "s": [[x["code_departement"], x["commune"], x["service"], SECTEURS.index(x["secteur"]), STATUTS.index(x["statut"]),
           int(x["mobilisation_reperee"] == "oui"), int(x["nb_articles"] or 0), x["premier_article"], x["dernier_article"],
           x["titre_dernier_article"], x["lien"], x["source"], x["remarque"], x["structure"], point(x),
           x["code_commune"] or "d" + x["code_departement"]] for x in
          sorted(LIGNES, key=lambda x: (x["dernier_article"], x["commune"]), reverse=True)],
    "d": {c: [noms[c], region_dep.get(c, "")] for c, _, _ in traces},
    "r": dict(sorted(regions.items(), key=lambda kv: kv[1])),
    "se": SECTEURS, "st": STATUTS,
}
# Pas d'encadré de la petite couronne sur cette carte : le zoom le remplace, et les points y seraient en double
chemins = "".join(f'<path class="dep" data-c="{c}" d="{d_}"/>' for c, d_, z in traces if not z)
boites = "".join(f'<rect class="encadre" x="{x}" y="{y}" width="{w}" height="{h}" rx="4" fill="none" style="stroke:var(--ring)"/>'
                 f'<text x="{x + w / 2}" y="{y + h - 5}" text-anchor="middle" font-size="9" style="fill:var(--muted)">{lib}</text>'
                 for x, y, w, h, lib in cadres if lib != "Petite couronne")
STYLE_COULEURS = ("<style>\n:root { " + " ".join(f"--se{i}: {COULEURS[s][0]};" for i, s in enumerate(SECTEURS)) + " }\n"
                  + "@media (prefers-color-scheme: dark) { :root:not([data-theme=\"light\"]) { "
                  + " ".join(f"--se{i}: {COULEURS[s][1]};" for i, s in enumerate(SECTEURS)) + " } }\n"
                  + ":root[data-theme=\"dark\"] { " + " ".join(f"--se{i}: {COULEURS[s][1]};" for i, s in enumerate(SECTEURS)) + " }\n"
                  + "".join(f".mob-carte .pts .se{i}, .pastille.se{i} {{ fill: var(--se{i}); background: var(--se{i}); }}\n" for i in range(len(SECTEURS)))
                  + "</style>")
EPINGLE = "M0 0C-1.2-3.2-5-5.6-5-9.4A5 5 0 0 1 5-9.4C5-5.6 1.2-3.2 0 0Z"  # épingle de 5 px de rayon, pointe en (0, 0)

explorateur = f"""
<section id="carte" class="explorateur">
  <h2>La carte des luttes locales</h2>
  <p>Chaque point est une commune où la presse locale a rapporté la menace, la fermeture ou la dégradation d'un service public ; les épingles signalent une mobilisation repérée. Touchez un point pour lire les articles, un département pour le sélectionner ; filtrez par région, secteur ou statut.</p>
  <div class="filtres">
    <div class="listes">
      <label>Région <select id="f-region"><option value="">Toutes les régions</option></select></label>
      <label>Département <select id="f-dep"><option value="">Tous les départements</option></select></label>
      <label>Commune ou mot-clé <input id="f-texte" type="search" placeholder="Rechercher…"></label>
    </div>
    <fieldset><legend>Afficher</legend><div class="puces" id="f-mob">
      <button type="button" data-v="0" aria-pressed="true">Tout</button><button type="button" data-v="1" aria-pressed="false">Mobilisations repérées</button><button type="button" data-v="2" aria-pressed="false">Sans mobilisation repérée</button>
    </div></fieldset>
    <fieldset><legend>Secteurs</legend><div class="puces" id="f-secteurs"></div></fieldset>
    <fieldset><legend>Statuts</legend><div class="puces" id="f-statuts"></div></fieldset>
    <div class="cases">
      <label><input type="checkbox" id="f-prive"> Inclure les {NP['total']} structures signalées comme privées ou associatives</label>
      <button type="button" id="f-raz">Tout réinitialiser</button>
    </div>
  </div>
  <p class="compte" id="compte" role="status"></p>
  <p class="telecharger"><a href="donnees/mobilisations_situations.csv" download>Télécharger la liste complète des situations (CSV)</a></p>
  <div class="vue">
    <div class="carte mob-carte">
      <div class="cadre">
        <svg viewBox="0 0 {LARG} {HAUT_CARTE}" role="img" aria-label="Carte des communes où une situation a été relevée">{boites}<g class="deps">{chemins}</g><g class="pts"></g></svg>
        <div class="zoom" role="group" aria-label="Zoom"><button type="button" id="z-plus" aria-label="Zoomer">+</button><button type="button" id="z-moins" aria-label="Dézoomer">−</button><button type="button" id="z-raz" aria-label="Vue d'ensemble">⟲</button></div>
        <div class="bulle" role="status"></div>
      </div>
      <div class="legende-pts">
        <span><svg viewBox="-6 -12 12 13" width="12" height="13"><path d="{EPINGLE}" class="leg-ep"/></svg>mobilisation repérée</span>
        <span><svg viewBox="-5 -5 10 10" width="10" height="10"><circle r="3.5" class="leg-pt"/></svg>sans mobilisation repérée</span>
        <span><svg viewBox="-8 -8 16 16" width="14" height="14"><circle r="7" class="leg-pt"/><text y="3" text-anchor="middle" font-size="8" fill="#fff">3</text></svg>plusieurs situations dans la commune</span>
        <span><svg viewBox="-5 -5 10 10" width="10" height="10"><circle r="3.5" class="leg-creux"/></svg>commune non précisée (centre du département)</span>
      </div>
      <p class="limite">La densité des points dépend aussi de la couverture par la presse locale : une zone sans point n'est pas une zone sans lutte.</p>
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
  var VB0 = svg.getAttribute('viewBox').split(' ').map(Number), vb = VB0.slice(), PAS = 40, montre = PAS;
  var etat = { region: '', dep: '', commune: '', se: {}, st: {}, mob: 0, prive: false, q: '' };
  D.se.forEach(function (_, i) { etat.se[i] = true; });
  D.st.forEach(function (_, i) { etat.st[i] = true; });
  var MOIS = ['janv.', 'févr.', 'mars', 'avr.', 'mai', 'juin', 'juil.', 'août', 'sept.', 'oct.', 'nov.', 'déc.'];
  function date(iso) { var p = iso.split('-'); return (+p[2]) + ' ' + MOIS[+p[1] - 1] + ' ' + p[0]; }
  function norm(t) { return t.toLowerCase().normalize('NFD').replace(/[\\u0300-\\u036f]/g, ''); }
  function el(tag, cls, txt) { var e = document.createElement(tag); if (cls) e.className = cls; if (txt != null) e.textContent = txt; return e; }
  function sel(tag, attrs) { var e = document.createElementNS(NS, tag); for (var k in attrs) e.setAttribute(k, attrs[k]); return e; }
  // Communes non précisées : placées au centre du département (tracé de métropole ou encadré d'outre-mer)
  var centres = {};
  Array.prototype.forEach.call(deps, function (p) { if (!p.dataset.z) { var b = p.getBBox(); centres[p.dataset.c] = [b.x + b.width / 2, b.y + b.height / 2]; } });
  D.s.forEach(function (s) { if (!s[14]) { s[14] = centres[s[0]]; s.creux = true; } });
  function garde(s, sauf) {
    if (!etat.prive && s[13]) return false;
    if (sauf !== 'mob' && ((etat.mob === 1 && !s[5]) || (etat.mob === 2 && s[5]))) return false;
    if (sauf !== 'se' && !etat.se[s[3]]) return false;
    if (sauf !== 'st' && !etat.st[s[4]]) return false;
    if (sauf !== 'geo') {
      if (etat.commune && s[15] !== etat.commune) return false;
      if (etat.dep && s[0] !== etat.dep) return false;
      if (!etat.dep && etat.region && D.d[s[0]][1] !== etat.region) return false;
    }
    if (etat.q) { var t = norm(s[1] + ' ' + s[2] + ' ' + s[9] + ' ' + D.d[s[0]][0]); if (t.indexOf(etat.q) < 0) return false; }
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
  puces('f-secteurs', D.se, 'se', true); puces('f-statuts', D.st, 'st');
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
  // Points : un par commune, couleur du secteur le plus cité, épingle si une mobilisation est repérée
  var visibles = [];
  function dessiner() {
    while (calque.firstChild) calque.removeChild(calque.firstChild);
    var k = vb[2] / VB0[2], groupes = {}, ordre = [];
    visibles.forEach(function (s) { if (!groupes[s[15]]) { groupes[s[15]] = []; ordre.push(s[15]); } groupes[s[15]].push(s); });
    ordre.sort(function (a, b) {
      var ma = groupes[a].some(function (s) { return s[5]; }), mb = groupes[b].some(function (s) { return s[5]; });
      return (ma - mb) || (groupes[a][0][14][1] - groupes[b][0][14][1]);
    });
    ordre.forEach(function (cle) {
      var g = groupes[cle], s0 = g[0], x = s0[14][0], y = s0[14][1], nb = g.length, cpt = {}, plus = 0, se = 0;
      var mob = g.some(function (s) { return s[5]; });
      g.forEach(function (s) { cpt[s[3]] = (cpt[s[3]] || 0) + 1; if (cpt[s[3]] > plus) { plus = cpt[s[3]]; se = s[3]; } });
      var grp = sel('g', { 'class': 'pt se' + se + (s0.creux ? ' creux' : '') + (etat.commune === cle ? ' actif' : ''), transform: 'translate(' + x + ' ' + y + ') scale(' + k + ')', tabindex: '0' });
      grp.setAttribute('aria-label', (s0.creux ? 'Commune non précisée' : s0[1]) + ', ' + nb + ' situation' + (nb > 1 ? 's' : ''));
      if (mob) {
        var e = 1.2 + (nb > 1 ? 0.25 + Math.sqrt(nb) * 0.15 : 0);
        grp.appendChild(sel('path', { d: EP, transform: 'scale(' + e + ')' }));
        if (nb > 1) { var t = sel('text', { y: -9.4 * e, 'text-anchor': 'middle', 'dominant-baseline': 'central', 'font-size': 6.5 }); t.textContent = nb; grp.appendChild(t); }
      } else {
        grp.appendChild(sel('circle', { r: nb > 1 ? 4.8 + Math.sqrt(nb) * 1.6 : 4 }));
        if (nb > 1) { var t2 = sel('text', { 'text-anchor': 'middle', 'dominant-baseline': 'central', 'font-size': 6.5 }); t2.textContent = nb; grp.appendChild(t2); }
      }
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
    bulle.appendChild(el('strong', '', (g[0].creux ? 'Commune non précisée' : g[0][1]) + ' (' + D.d[g[0][0]][0] + ')'));
    g.slice(0, 4).forEach(function (s) { bulle.appendChild(el('div', '', s[2] + ' · ' + D.st[s[4]])); });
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
    [['f-secteurs', 'se', 3], ['f-statuts', 'st', 4]].forEach(function (z) {
      var k = {}; D.s.forEach(function (s) { if (garde(s, z[1])) k[s[z[2]]] = (k[s[z[2]]] || 0) + 1; });
      Array.prototype.forEach.call($(z[0]).children, function (b) {
        b.setAttribute('aria-pressed', etat[z[1]][b.dataset.i] ? 'true' : 'false');
        b.querySelector('.n').textContent = ' ' + (k[b.dataset.i] || 0);
      });
    });
    Array.prototype.forEach.call($('f-mob').children, function (b) { b.setAttribute('aria-pressed', +b.dataset.v === etat.mob ? 'true' : 'false'); });
    var l = D.s.filter(function (s) { return garde(s); });
    var nbMob = l.filter(function (s) { return s[5]; }).length;
    var sc = etat.commune && D.s.filter(function (s) { return s[15] === etat.commune; })[0];
    var lieu = sc ? (sc.creux ? 'commune non précisée, ' : sc[1] + ', ') + D.d[sc[0]][0] : etat.dep ? D.d[etat.dep][0] : (etat.region ? D.r[etat.region] : 'France entière');
    $('compte').textContent = l.length + ' situation' + (l.length > 1 ? 's' : '') + ' · ' + lieu + ' · dont ' + nbMob + ' avec une mobilisation repérée';
    var cc = $('choix-commune'); cc.innerHTML = '';
    if (etat.commune) {
      var s0 = D.s.filter(function (s) { return s[15] === etat.commune; })[0];
      var bc = el('button', 'puce-commune', (s0.creux ? 'Commune non précisée, ' + D.d[s0[0]][0] : s0[1]) + '  ✕'); bc.type = 'button';
      bc.setAttribute('aria-label', 'Retirer le filtre sur la commune');
      bc.addEventListener('click', function () { etat.commune = ''; maj(); }); cc.appendChild(bc);
    }
    var liste = $('liste'); liste.innerHTML = '';
    l.slice(0, montre).forEach(function (s) {
      var a = el('article', 'sit');
      var t = el('div', 'sit-tete'); t.appendChild(el('i', 'pastille se' + s[3])); t.appendChild(el('strong', '', s[1])); t.appendChild(el('span', '', D.d[s[0]][0] + ' (' + s[0] + ')')); a.appendChild(t);
      var b = el('div', 'badges');
      b.appendChild(el('span', 'b st' + s[4], D.st[s[4]])); b.appendChild(el('span', 'b', s[2]));
      if (s[5]) b.appendChild(el('span', 'b mob', 'Mobilisation repérée'));
      if (s[13]) b.appendChild(el('span', 'b', s[13] === 'privee' ? 'Structure privée' : 'Structure associative'));
      a.appendChild(b);
      if (/^https?:\\/\\//.test(s[10])) { var lien = el('a', 'titre', s[9]); lien.href = s[10]; lien.target = '_blank'; lien.rel = 'noopener noreferrer'; a.appendChild(lien); }
      else a.appendChild(el('p', 'titre', s[9]));
      a.appendChild(el('p', 'meta', s[11] + ' · dernier article le ' + date(s[8]) + (s[6] > 1 ? ' · ' + s[6] + ' articles depuis le ' + date(s[7]) : '')));
      if (s[12]) a.appendChild(el('p', 'remarque', 'Remarque : ' + s[12]));
      liste.appendChild(a);
    });
    if (!l.length) liste.appendChild(el('p', 'vide', 'Aucune situation ne correspond à ces filtres.'));
    $('plus').hidden = l.length <= montre;
    $('plus').textContent = 'Afficher ' + Math.min(PAS, l.length - montre) + ' situations de plus (' + (l.length - montre) + ' restantes)';
  }
  $('plus').addEventListener('click', function () { montre += PAS; maj(); });
  $('f-region').addEventListener('change', function (e) { etat.region = e.target.value; etat.dep = ''; etat.commune = ''; remplirDeps(); cadrerRegion(); montre = PAS; maj(); });
  $('f-dep').addEventListener('change', function (e) {
    etat.dep = e.target.value; etat.commune = '';
    if (etat.dep && etat.region !== D.d[etat.dep][1]) { etat.region = D.d[etat.dep][1]; $('f-region').value = etat.region; remplirDeps(); cadrerRegion(); }
    montre = PAS; maj();
  });
  $('f-texte').addEventListener('input', function (e) { etat.q = norm(e.target.value.trim()); montre = PAS; maj(); });
  Array.prototype.forEach.call($('f-mob').children, function (b) { b.addEventListener('click', function () { etat.mob = +b.dataset.v; montre = PAS; maj(); }); });
  $('f-prive').addEventListener('change', function (e) { etat.prive = e.target.checked; montre = PAS; maj(); });
  $('f-raz').addEventListener('click', function () {
    etat.region = ''; etat.dep = ''; etat.commune = ''; etat.mob = 0; etat.prive = false; etat.q = '';
    D.se.forEach(function (_, i) { etat.se[i] = true; }); D.st.forEach(function (_, i) { etat.st[i] = true; });
    $('f-region').value = ''; $('f-texte').value = ''; $('f-prive').checked = false;
    remplirDeps(); cadrerRegion(); montre = PAS; maj();
  });
  Array.prototype.forEach.call(deps, function (p) {
    p.addEventListener('pointermove', function (e) {
      if (aGlisse) return;
      var c = p.dataset.c, k = visibles.filter(function (s) { return s[0] === c; }).length;
      bulle.innerHTML = ''; bulle.appendChild(el('strong', '', D.d[c][0]));
      bulle.appendChild(el('div', '', k ? k + ' situation' + (k > 1 ? 's' : '') + ' relevée' + (k > 1 ? 's' : '') : 'aucune situation relevée'));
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
f_actee, f_part, menace, degrade = (ST[s] for s in ("Fermeture actée ou annoncée", "Fermeture partielle", "Menace de fermeture", "Service dégradé"))
g_st = barres_h([(s, v) for s, v in ST.items()], n, "Situations relevées par statut", couleur="var(--alerte)")
s_st = section("0", "Où en sont-elles", f"{n(f_actee)} fermetures actées ou annoncées et {n(f_part)} fermetures partielles", g_st, f"""
  <p class="take">Sur {n(T)} situations relevées, <strong>{n(f_actee)}</strong> concernent une fermeture actée ou annoncée et <strong>{n(f_part)}</strong> une fermeture partielle ; {n(menace)} sont des menaces de fermeture et {n(degrade)} des services dégradés.</p>
  <p>Une mobilisation (pétition, rassemblement, motion, collectif…) est repérée dans les articles pour {n(C['mobilisation_reperee'])} d'entre elles ({part(C['mobilisation_reperee'])}).</p>
  {limite(f"statut attribué d'après les articles, à la date du dernier article : la situation a pu évoluer depuis. Pour {n(C['issue_signalee'])} situations, la source note que la fermeture a été évitée, repoussée ou démentie (remarque affichée dans la liste).")}""")

top = list(SE.items())
g_se = barres_h(top, n, "Situations relevées par secteur")
s_se = section("0", "Quels services", f"Santé, La Poste et école : {part(sum(v for _, v in top[:3]))} des situations relevées", g_se, f"""
  <p class="take">{top[0][0]} ({n(top[0][1])}), {top[1][0]} ({n(top[1][1])}) et {top[2][0].lower()} ({n(top[2][1])}) rassemblent <strong>{part(sum(v for _, v in top[:3]))}</strong> des situations.</p>
  <p>Le service le plus cité est le bureau de poste ({n(C['par_service']['Bureau de poste'])} situations), devant l'école ({n(C['par_service']['École'])}) et l'hôpital ({n(C['par_service']['Hôpital'])}).</p>
  {limite("regroupement en secteurs fait par le projet à partir du service indiqué par la source (table explicite dans nettoyer_mobilisations.py) ; une situation peut concerner plusieurs établissements (par exemple une liste de bureaux de poste).")}""")

lect = lecture("Ces situations ne mesurent pas le nombre de fermetures en France : elles montrent où des habitants, des élus ou des personnels se sont élevés publiquement contre la perte d'un service de proximité, et où la presse locale l'a rapporté. Les secteurs les plus cités, santé, La Poste et école, sont aussi ceux dont les autres pages de ce site mesurent le recul.")

# Tableau « Votre département »
lignes_tab = "".join(
    f'<tr><td data-v="{c}">{c}</td><td data-v="{o["departement"]}">{o["departement"]}</td><td data-v="{o["region"]}">{o["region"]}</td>'
    f'<td class="num" data-v="{o["total"]}">{o["total"]}</td><td class="num" data-v="{o["mobilisation"]}">{o["mobilisation"]}</td>'
    f'<td class="num" data-v="{o["fermeture_actee"]}">{o["fermeture_actee"]}</td><td data-v="{o["secteur_principal"]}">{o["secteur_principal"]}</td></tr>'
    for c, o in C["par_departement"].items())
tableau = f"""
<section id="departements">
  <h3>0 · Votre département</h3>
  <h2>Les situations relevées, département par département</h2>
  <p>Cliquez sur un en-tête pour trier ; tapez un nom ou un numéro pour filtrer. Seuls les {n(C['nb_departements'])} départements où au moins une situation a été relevée figurent dans le tableau.</p>
  <input id="filtre" type="search" placeholder="Rechercher un département…" aria-label="Rechercher un département">
  <div class="tbl"><table id="tdep">
    <thead><tr><th>N°</th><th>Département</th><th>Région</th><th class="num">Situations relevées</th><th class="num">dont mobilisation repérée</th><th class="num">dont fermeture actée ou annoncée</th><th>Secteur le plus cité</th></tr></thead>
    <tbody>{lignes_tab}</tbody>
  </table></div>
  <p><strong>Source :</strong> relevé « Luttes locales contre les fermetures », articles parus du {jour(C['premier_article_min'])} au {jour(C['dernier_article_max'])}, hors structures signalées comme privées ou associatives.</p>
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

fiab = f"""
<section id="fiabilite">
  <h3>0 · Fiabilité</h3>
  <h2>Ce qu'il faut garder en tête</h2>
  <div class="tbl"><table>
    <tr><th>Donnée</th><th>Limite</th><th>Conséquence</th></tr>
    <tr><td>Source</td><td>Veille de la presse locale et régionale ({n(C['nb_titres_presse'])} sites de presse, {n(C['nb_articles'])} articles), non exhaustive</td><td>Chiffres minimums ; la carte reflète aussi la couverture des titres de presse selon les territoires</td></tr>
    <tr><td>Unité</td><td>Une situation = une commune et un service, rapportés dans au moins un article ; une ligne peut concerner plusieurs établissements</td><td>Ne mesure pas un nombre d'établissements fermés</td></tr>
    <tr><td>Statut</td><td>Attribué d'après les articles, à la date du dernier article ; {n(C['issue_signalee'])} situations avec fermeture évitée, repoussée ou démentie selon la source</td><td>La situation a pu évoluer ; remarque affichée dans la liste</td></tr>
    <tr><td>Mobilisation repérée</td><td>Indiquée quand un article mentionne une mobilisation</td><td>L'absence d'indication ne prouve pas l'absence de mobilisation</td></tr>
    <tr><td>Structures non publiques</td><td>{n(NP['total'])} situations signalées par la source comme privées ({n(NP.get('privee', 0))}) ou associatives ({n(NP.get('associative', 0))})</td><td>Exclues des chiffres ; consultables sur la carte en cochant la case prévue</td></tr>
    <tr><td>Communes</td><td>{n(C['commune_a_verifier'])} situations dont la commune est à vérifier selon la source ; {n(C['commune_non_localisee'])} sans commune précise ; {n(C['commune_rapprochee'])} rapprochée d'une commune officielle (agglomération de Saint-Étienne placée à Saint-Étienne)</td><td>Points placés au centre de la commune ; sans commune précise, au centre du département (marqueur creux) ; remarques affichées dans la liste</td></tr>
    <tr><td>Secteurs</td><td>Regroupement des services fait par le projet (table explicite dans le script)</td><td>Le service d'origine reste affiché pour chaque situation</td></tr>
  </table></div>
</section>"""
date_tel = jour(open("donnees_brutes/mobilisations/date_telechargement.txt", encoding="utf-8").readline().strip())
sources = f"""
<section>
  <h3>Sources</h3>
  <p>Relevé « Luttes locales contre les fermetures » (Voix Locales), veille de la presse locale et régionale ; export du {date_tel}. Chaque situation renvoie à l'article de presse qui la rapporte : c'est la source à consulter pour la vérifier. Contours des départements : Etalab, contours administratifs 2024 ; position des communes : point central fourni par l'API Découpage administratif (geo.api.gouv.fr) ; Licence Ouverte.</p>
  <p>Calculs rejouables : <code>nettoyer_mobilisations.py</code>, <code>calculer_chiffres_mobilisations.py</code> puis <code>generer_rapport_mobilisations.py</code>.</p>
</section>"""

bandeau = ('<div class="take" style="border-color:var(--warn)"><strong>Brouillon en cours de vérification</strong> : '
           'chiffres non encore validés de façon indépendante, ne pas diffuser.</div>') if BROUILLON else ""
tuiles = f"""
  <div class="tiles">
    <div class="tile"><div class="v">{n(T)}</div><div class="l">situations relevées dans la presse locale depuis le {jour(C['date_debut'])}</div></div>
    <div class="tile"><div class="v">{n(C['mobilisation_reperee'])}</div><div class="l">avec une mobilisation repérée dans les articles</div></div>
    <div class="tile"><div class="v">{n(f_actee)}</div><div class="l">fermetures actées ou annoncées, et {n(f_part)} fermetures partielles</div></div>
    <div class="tile"><div class="v">{n(C['nb_communes'])}</div><div class="l">communes dans {n(C['nb_departements'])} départements</div></div>
  </div>"""
entete = f"""
<header>
  <div class="eyebrow">Mobilisations locales · veille de la presse régionale</div>
  <h1>Depuis le 1er septembre, la presse locale a rapporté {n(T)} situations de services publics menacés, fermés ou dégradés, dans {n(C['nb_departements'])} départements</h1>
  <p class="lead">Écoles, bureaux de poste, urgences, maternités, casernes de pompiers : la carte et la liste ci-dessous recensent les situations rapportées par la presse locale entre le {jour(C['premier_article_min'])} et le {jour(C['dernier_article_max'])}, avec un lien vers chaque article.</p>
  {bandeau}
  {tuiles}
</header>"""

corps = s_st + s_se + lect + tableau + fiab
corps = corps.replace("<p><strong>Limite", '<p class="limite"><strong>Limite')
compteur = iter(range(1, 100))
corps = re.sub(r"<h3>\d+ · ", lambda _: f"<h3>{next(compteur)} · ", corps)
corps = alleger_limites(corps)
sommaire = ('<nav class="sommaire" aria-label="Sommaire"><a href="#carte">La carte</a><a href="#departements">Votre département</a>'
            '<a href="#fiabilite">Fiabilité</a></nav>')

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
.liste-sit { display: grid; gap: 10px; max-height: 760px; overflow-y: auto; padding-right: 4px; }
#liste { display: grid; gap: 10px; }
.sit { display: grid; gap: 6px; padding: 12px 14px; border-radius: 10px; background: var(--surface); border: 1px solid var(--ring); }
.sit-tete { display: flex; flex-wrap: wrap; gap: 4px 10px; align-items: baseline; }
.sit-tete span { font-size: 13px; color: var(--ink-2); }
.badges { display: flex; flex-wrap: wrap; gap: 5px; }
.b { font-size: 12px; font-weight: 600; padding: 2px 8px; border-radius: 99px; background: var(--bg); border: 1px solid var(--ring); color: var(--ink-2); }
.b.st0 { background: var(--alerte); border-color: var(--alerte); color: #fff; }
.b.st1 { border-color: var(--alerte); color: var(--alerte); }
.b.mob { background: var(--accent-wash); color: var(--ink); }
.sit .titre { font-weight: 600; line-height: 1.35; color: var(--s1); margin: 0; }
.sit .meta, .sit .remarque, .vide { font-size: 13px; color: var(--ink-2); margin: 0; }
.sit .remarque { font-style: italic; }
@media (max-width: 820px) { .vue { grid-template-columns: minmax(0, 1fr); } .mob-carte { position: static; } .liste-sit { max-height: none; overflow: visible; } }
@media (max-width: 720px) { .row { grid-template-columns: minmax(0, 1fr); } .tiles { grid-template-columns: repeat(2, minmax(0, 1fr)); } }
a { color: var(--s1); }
</style>"""
modele = open(MODELE_STYLE, encoding="utf-8").read()
tete = re.search(r"(?s)^.*?</style>", modele).group(0)
tete = re.sub(r'<link[^>]*fonts\.(?:googleapis|gstatic)\.com[^>]*>\s*', "", tete)
tete = re.sub(r"<title>.*?</title>", "<title>Mobilisations locales</title>", tete)
html = ('<!doctype html>\n<html lang="fr">\n<head>\n<meta charset="utf-8">\n'
        '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
        + tete + "\n" + STYLE_MILITANT + "\n" + STYLE_CARTE + "\n" + STYLE_SUPPL + "\n" + STYLE_COULEURS + "\n</head>\n<body>\n<div class=\"wrap\">"
        + entete + explorateur + sommaire + corps + sources + "\n</div>\n</body>\n</html>\n")
with open(SORTIE, "w", encoding="utf-8") as f:
    f.write(html)
print(f"{SORTIE} généré ({len(html) // 1024} Ko, {len(LIGNES)} situations dans la liste){' — BROUILLON' if BROUILLON else ''}")
