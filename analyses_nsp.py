"""Analyses du collectif Nos services publics affichées à côté des graphiques (EDR-029 à EDR-031).

Textes repris du document fourni « Graphiques_et_rapport_NSP2025 (1).docx » (pages Transports, La Poste, Logement, Éducation, Territoires) ;
ceux de la page Santé sont dans generer_rapport_sante.py. Aucun chiffre du site n'est saisi ici.
"""
R23, R24, R25 = (f"Rapport sur l’état des services publics {a}" for a in (2023, 2024, 2025))

# clé -> (paragraphes, référence)
ANALYSES = {
    # Transports
    "lignes": (["Il n’y a pas de transport en commun qui dessert les villages. Charles se rappelle l’époque où la gare du village était encore en service. Il pouvait se rendre facilement à Joigny, Auxerre ou Sens. La gare est aujourd’hui un bâtiment laissé à l’abandon […]"], f"{R25}, p. 67"),
    "ter": (["Pour le ferroviaire, la priorité accordée aux lignes à grande vitesse ces dernières décennies s’est opérée au détriment du réseau classique, qui a très mal vieilli.",
             "Sur un réseau dégradé, des ralentissements de circulation s’imposent pour garantir la sécurité au détriment de la qualité de service."], f"{R23}, p. 31"),
    "dessertes": (["Les réseaux urbains ne pouvaient pas s’étendre hors de ces périmètres des transports urbains, rebaptisés « ressorts territoriaux ». Les collectivités en charge des transports interurbains, conseils départementaux puis régionaux, n’ont généralement eu les moyens d’assurer qu’une desserte minimaliste - un ou deux allers-retours par jour pour les besoins scolaires, des dessertes ferroviaires comme des dessertes interurbaines de cars concentrées avant tout sur les heures de pointe de semaine."], f"{R23}, p. 28"),
    # La Poste
    "reseau_postal": (["Le nombre de communes disposant d’un bureau de poste a ainsi régressé de 34 % sur 35 ans, entre 1980 et 2015, puis chuté de 11,7 % entre 2015 et 2020, soit un rythme de disparition deux fois et demie supérieur […]"], f"{R25}, p. 101"),
    "sans_bureau": (["Seule La Poste, au titre de sa mission d’aménagement du territoire définie par la loi, est tenue d’assurer une distance de référence (5 km) traduite en temps de trajet maximum (20 minutes). Les autres services poursuivent seulement des objectifs […]"], f"{R25}, p. 107"),
    "heures": (["Jacques et Lorette ont quant à eux régulièrement besoin des services postaux. Ils ont vu le bureau de poste de la commune devenir une agence postale communale, avec une réduction drastique des plages d’ouverture."], f"{R25}, p. 66"),
    # Logement social
    "production": (["Le parc social n’est pas suffisant pour répondre aux besoins des ménages et les dispositifs d’hébergement sont embolisés. Le manque de solutions pour les ménages les plus modestes pèse naturellement sur la demande en logement social, en hausse de 38 % en 10 ans : 2,4 millions de ménages sont en attente pour un parc qui ne compte que 5 millions de logements.",
                    "Le retrait progressif de l’État, accentué depuis 2017 par la mise en place d’une ponction sur la trésorerie des bailleurs sociaux, fragilise le financement du logement social. […] Cette dynamique a des effets directs sur la construction de logements sociaux en baisse d’un tiers depuis huit ans […]"], f"{R23}, p. 23 ; {R25}, p. 264"),
    "sru": (["L’enquête du Défenseur des droits réalisée en 2021 dans les communes carencées au titre de la loi SRU montre ainsi que « dans tous les sites enquêtés, le “lien avec la commune”, qu’il soit de nature familiale ou professionnelle, est pris en compte par les commissions d’attributions comme un critère décisif pour se “protéger” de candidatures non désirées ».",
             "Le nombre de demandeurs de logements sociaux augmente ainsi de plus de 6 % par an depuis 2021, pour atteindre 2,8 millions de demandeurs en 2024."], f"{R25}, p. 267 et 268"),
    "aides": (["Introduite en 2017 dans le cadre de la loi de finances, la « Réduction de loyers de solidarité » (RLS) vise à compenser la baisse des aides personnalisées au logement (APL) versées aux locataires du parc social, en imposant aux bailleurs une diminution équivalente des loyers."], f"{R25}, p. 268"),
    # Éducation
    "ecoles": (["Ces fermetures d’établissements sont très inégalement réparties sur le territoire. La moyenne nationale du ratio ouverture/fermeture depuis 1970 est de 8 ouvertures pour 10 fermetures. Cependant, plusieurs académies sont bien en deçà de cette moyenne, au moins quatre académies sont autour de 5 ouvertures pour 10 fermetures : Normandie, Nancy-Metz et Clermont-Ferrand […]"], f"{R25}, p. 191"),
    "mixite": (["Ainsi, si la ségrégation sociale diminue depuis 20 ans au sein des collèges publics, elle augmente entre les établissements publics et les établissements privés sous contrat, qui sont financés par l’État. Au niveau national, les enfants de milieux défavorisés représentent seulement 18,3 % des élèves des collèges privés contre 42,6 % dans l’enseignement public."], f"{R25}, p. 201"),
    "superieur": (["Malgré la démocratisation des études supérieures depuis les années 1960, la part des enfants de cadres ou de professions intermédiaires détenant un diplôme d’enseignement supérieur (67 %) reste près de deux fois supérieure à celle des enfants d’ouvriers ou d’employés (37 %), et trois fois supérieure concernant les diplômé·e·s d’une grande école (16 % contre 5 %)."], f"{R24}, p. 4"),
    # Territoires
    "carte_cumul": (["Le premier cluster regroupe des territoires dont l’accès aux services publics est plus limité que la moyenne, sans particularité notable sur le plan éducatif. Ces départements se caractérisent surtout par une prédominance de centres urbains intermédiaires et de zones rurales dispersées, et ils présentent généralement des niveaux de revenu plus faibles."], f"{R25}, p. 53"),
    "cumuls": (["L’étude de l’ANCT et de l’INRAE […] constate qu’une vingtaine de départements, ruraux ou très ruraux, situés à l’écart des grandes métropoles, comptent davantage de centres fragiles (tous niveaux confondus) que de centres « moyens » ou « dynamiques »."], f"{R25}, p. 50"),
    "ecarts": (["Rapporter cette évolution des implantations de services publics à l’évolution des besoins de la population tend à montrer une toute autre image : celle d’un décalage croissant entre les services publics et la population qui accentue, par les inégalités qu’il creuse, une multiplicité de fissures sociales et territoriales qui dépassent largement celle de la densité de la population."], f"{R25}, p. 16"),
}

STYLE_NSP = """<style>
.source { margin: 8px 0 0; font-size: 13px; color: var(--ink-2); }
.nsp { padding: 16px 20px; border-left: 5px solid var(--s1); border-radius: 10px; background: var(--accent-wash); display: grid; gap: 8px; }
.nsp h4 { margin: 0; font-size: 16px; color: var(--ink); }
.nsp p { margin: 0; max-width: 80ch; }
.nsp .ref { font-size: 13px; color: var(--ink-2); }
</style>"""


def encadre(analyse):
    """Encadré « L'analyse du collectif Nos services publics »."""
    textes, ref = analyse if isinstance(analyse, tuple) else ANALYSES[analyse]
    return ('<aside class="nsp"><h4>L’analyse du collectif Nos services publics</h4>'
            + "".join(f"<p>{x}</p>" for x in textes) + f'<p class="ref">Nos services publics, {ref}</p></aside>')


def fiche(sec, legendes, analyse):
    """Section d'un rapport : le graphique, ses lignes de source, et l'analyse du collectif à la place des commentaires."""
    k = sec.index('<div class="note">')
    lignes = "".join(f'<p class="source">{x}</p>' for x in legendes)
    return sec[:k].rstrip()[:-len("</div>")] + f'{lignes}</div>\n    <div class="note">{encadre(analyse)}</div>\n  </div>\n</section>'
