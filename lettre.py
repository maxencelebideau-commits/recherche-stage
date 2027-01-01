"""Lettre de motivation locale (sans IA) pour une offre.

La lettre ne s'appuie que sur des expériences réelles du CV : elle choisit celles qui
correspondent aux thèmes de l'offre et cite les missions de l'offre, mais n'affirme
jamais une compétence demandée qui n'est pas dans le CV."""
import re
from datetime import date

import analyse
import cv_adapt

MOIS = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre",
        "novembre", "décembre"]

# Expériences du CV racontées en une phrase, avec les thèmes qu'elles illustrent.
EXPERIENCES = [
    {"themes": {"industrie": 3, "terrain": 3, "qualite": 2, "equipe": 1, "logistique": 1},
     "texte": "Lors de mon stage ouvrier à l'usine Stellantis de Poissy (juillet 2026), j'ai travaillé sur une ligne "
              "d'assemblage automobile, au rythme de la chaîne, au contact des opérateurs et des chefs d'équipe."},
    {"themes": {"simulation": 3, "mesure": 3, "acoustique": 3, "batiment": 2, "data": 2, "mecanique": 2,
                "projet": 1, "conseil": 2, "equipe": 1},
     "texte": "À Centrale Lyon, j'ai mené en équipe la correction acoustique d'un amphithéâtre en plein air : "
              "identification d'un problème d'écho, quantification par des mesures sur site et une simulation "
              "numérique (SketchUp, CATT-Acoustic, traitement des données sous MATLAB), puis conception et mise "
              "en place de solutions correctives."},
    {"themes": {"projet": 3, "negociation": 3, "equipe": 2, "logistique": 1, "conseil": 1},
     "texte": "Responsable site du week-end d'intégration de Centrale Lyon, un événement de plus de 750 participants, "
              "j'ai recherché le lieu, négocié et signé le contrat d'hébergement, en coordination avec les pôles "
              "communication et logistique."},
    {"themes": {"budget": 3, "projet": 2, "equipe": 1},
     "texte": "Au sein du Bureau des Sports, je participe à la gestion administrative et financière de 18 clubs "
              "sportifs et à l'organisation d'événements inter-associations."},
    {"themes": {"logistique": 3},
     "texte": "Lors d'un stage chez Acanthe (Rueil-Malmaison), j'ai géré des stocks et traité des commandes en "
              "entrepôt."},
]

# Ce que chaque thème a réellement apporté (complète « Ces expériences m'ont familiarisé avec … »).
APPORTS = {
    "conseil": "une démarche structurée : identifier un problème, le quantifier puis proposer des solutions",
    "data": "l'exploitation de données pour étayer une décision",
    "simulation": "la modélisation et la simulation numérique",
    "mesure": "la conduite de mesures sur le terrain",
    "acoustique": "la résolution d'un problème technique concret, du diagnostic à la solution",
    "batiment": "un projet d'ingénierie appliqué à un ouvrage réel",
    "mecanique": "la conception de solutions techniques",
    "industrie": "la réalité d'une production industrielle en grande série",
    "terrain": "les contraintes du terrain",
    "qualite": "les exigences de cadence et de qualité",
    "projet": "l'organisation et la coordination d'un projet",
    "negociation": "la négociation avec des partenaires extérieurs",
    "equipe": "le travail en équipe",
    "budget": "le suivi administratif et financier",
    "logistique": "la gestion des flux et des stocks",
}

# Durée du stage : (dans une phrase, entre parenthèses).
DUREES = {
    3: ("trois mois, de mai à juillet 2027", "3 mois, mai – juillet 2027"),
    6: ("six mois, à partir de mai 2027", "6 mois, à partir de mai 2027"),
}

MOTIVATION = {
    "energie": "La transition énergétique est un domaine qui m'attire particulièrement ; ce stage serait pour moi "
               "l'occasion de découvrir concrètement ses enjeux aux côtés de vos équipes.",
    "conseil": "Le conseil m'attire pour la diversité des problématiques rencontrées et le travail au contact des "
               "clients ; ce stage serait pour moi l'occasion de découvrir ce métier de l'intérieur.",
    "industrie": "L'ingénierie industrielle m'attire pour son lien direct avec le terrain ; ce stage me permettrait "
                 "d'approfondir ce que j'ai découvert en usine.",
}


def _citation(texte, n=150):
    """Extrait court d'une mission de l'offre, coupé proprement, pour être cité entre guillemets."""
    texte = re.sub(r"\s+", " ", texte).strip(" .,;:-–•")
    if len(texte) > n:
        texte = texte[:n].rsplit(" ", 1)[0].rstrip(",;:") + "…"
    return texte


# Phrases de présentation ou d'avantages RH, à ne pas citer comme missions.
GENERIQUE_RE = re.compile(r"^(vous|au sein|accompagn|dans le cadre|jamais|pour |ainsi|en tant que|tout au long|"
                          r"rejoign|developpez|apprenez|explorez|beneficiez|de |d'|la persona|nous |notre |chez )")


def _missions_a_citer(offre, th):
    """Deux missions concrètes de l'offre, de préférence liées aux thèmes de ton CV."""
    candidates = []
    for i, m in enumerate(offre.get("missions", [])):
        n = analyse.norm(m).strip()
        if not 20 <= len(m) <= 170 or m.rstrip().endswith(":") or GENERIQUE_RE.match(n):
            continue
        pertinence = sum(1 for t in th if analyse.THEMES_RE[t].search(n))
        candidates.append((-pertinence, i, m))
    return [_citation(m) for _, _, m in sorted(candidates)[:2]]


def _de(nom):
    return ("d'" if analyse.norm(nom)[:1] in "aeiouyh" else "de ") + nom


def _liste(elements):
    return ", ".join(elements[:-1]) + " et " + elements[-1] if len(elements) > 1 else elements[0]


# ---------------------------------------------------------------- lettre « nucléaire »
# Modèle : la lettre Framatome écrite et validée par Maxence (décembre 2026). Tous les faits viennent de lui.
# Électifs de février à avril 2027 confirmés par Maxence le 01/01/2027 ; mêmes cours que sur le CV de l'offre.

# (motif cherché dans l'offre, « l'aborder par … », rattachement à la sûreté)
ANGLES = [
    (r"machine learning|deep learning|intelligence artificielle|\bia\b|data scien\w+|apprentissage (?:automatique|profond)|"
     r"donnees|big data|power ?bi", "la donnée et les outils numériques", False),
    (r"materiaux?|metallurgi\w*|soudage|soudures?|corrosion|fissur\w*|rupture|fatigue|grenaillage|alliages?|aciers?",
     "les matériaux", True),
    (r"calculs?|simulation\w*|modelisation\w*|elements finis|cfd|thermohydrauli\w*|neutroni\w*|thermomecani\w*|"
     r"dimensionnement|vibrat\w*|sismi\w*", "le calcul", True),
    (r"genie civil|geotechni\w*|beton|sols?|fondations?", "le génie civil", True),
    (r"electri\w*|controle.commande|automatis\w*|reseaux?", "les systèmes électriques", True),
    (r"surete|radioprotection|risques?|criticite|agressions?|accident\w*", "la sûreté", False),
    (r"essais?|mesures?|instrumentation|capteurs?|laboratoire|experimenta\w*", "l'expérimentation", True),
    (r"projets?|planning|pilotage|pmo|couts?|contrats?|achats?|budget\w*|supply|logisti\w*",
     "la gestion de projet", False),
    (r"production|methodes|usine|atelier|fabrication|maintenance|qualite|lean|amelioration continue",
     "la réalité industrielle", False),
]

ACOUSTIQUE = ("Lors d'un projet en équipe à Centrale Lyon, j'ai quantifié un problème acoustique par des mesures sur site "
              "et une simulation numérique, avec un traitement des données sous MATLAB : une première expérience de "
              "confrontation d'un modèle à la réalité.")
NUMERIQUE = ("Grâce à un projet de mathématiques mené l'an dernier, je suis également en mesure d'utiliser des méthodes "
             "numériques : schémas d'Euler, Runge-Kutta d'ordre 4 et descente de gradient.")
EH2_COURT = "Avec EH2, j'ai participé à un projet pour aider à trouver des sites adaptés aux parcs photovoltaïques."
EH2_IA = ("Avec EH2, j'ai participé en équipe à un projet d'intelligence artificielle pour aider à trouver des sites "
          "adaptés aux parcs photovoltaïques : j'y ai appris à partir d'un besoin concret pour construire un outil, "
          "puis à en évaluer les résultats.")
ORGANISATION = ("Membre du bureau du Bureau des Sports et responsable site pour le week-end d'intégration de Centrale "
                "Lyon, j'ai appris à coordonner une équipe et à communiquer avec des publics variés.")
STELLANTIS = ("Mon stage ouvrier chez Stellantis, à l'usine de Poissy, m'a montré les exigences de qualité et de rigueur "
              "d'un site industriel.")
ANGLAIS = "Enfin, mon niveau d'anglais (B2 – C1) me permettra de travailler sur une documentation technique en anglais."


def _angles(offre):
    """Angles de l'offre, du plus au moins présent (une mention dans le titre pèse beaucoup plus)."""
    titre = analyse.norm(offre["titre"])
    texte = analyse.norm(" ".join([offre.get("but") or ""] + (offre.get("missions") or [])))
    notes = []
    for i, (motif, *reste) in enumerate(ANGLES):
        rx = re.compile(r"\b(?:" + motif + r")\b")
        n = 5 * len(rx.findall(titre)) + min(4, len(rx.findall(texte)))
        if n:
            notes.append((-n, i, reste))
    return [r for _, _, r in sorted(notes, key=lambda x: x[:2])]


# Une mission citée commence par une action (verbe à l'infinitif ou nom d'action), pas par une phrase de présentation.
ACTION_RE = re.compile(
    r"(?:\d[.)] ?|l[ea] |les |l.)?(?:(?!premier|dernier|leader|atelier|chantier|metier|entre |votre |notre |autre )"
    r"\w{3,}(?:er|ir|ire|dre|tre)\b|(?:re)?(?:analyse|etude|calcul|mise en|suivi|developpement|dimensionnement|"
    r"traitement|recherche|redaction|pilotage|depouillement)\b|\w{4,}(?:ation|ition|isation|ution|ction)\b)")
BOILERPLATE_RE = re.compile(r"enquete administrative|candidat|collaborateurs? du|habilitation|handicap|rejoi|vimeo|"
                            r"recrut|gratification|teletravail|integrer|introduire le sujet|bibliographi|etat de l.art|"
                            r"decouvrir|formation|respecter|promouvoir|consignes|charte|portefeuille|connaissances|participer a la vie|bac ?\+")


def _mission_nucleaire(offre):
    """La mission de l'offre la plus parlante, citée telle quelle ; rien si aucune n'est assez nette."""
    motifs = [re.compile(r"\b(?:" + a[0] + r")\b") for a in ANGLES]
    choix = []
    for i, m in enumerate(offre.get("missions") or []):
        n = analyse.norm(m).strip(" -•*·")
        if not 35 <= len(m) <= 140 or m.rstrip().endswith((":", "…", "...", "?", "(")) or n.count("(") != n.count(")"):
            continue
        if not ACTION_RE.match(n) or BOILERPLATE_RE.search(n):
            continue
        choix.append((-sum(1 for rx in motifs if rx.search(n)), i, m))
    if not choix:
        return ""
    return re.sub(r"^\d[.)]\s*", "", _citation(min(choix)[2]))


def _ville(offre):
    v = re.sub(r"\s*\(.*?\)|\bcedex\b.*|\b\d{5}\b", "", (offre.get("lieu") or "").split(",")[0], flags=re.I).strip(" -")
    if not v or len(v) > 30 or re.search(r"\d|france|/|cnpe|campus|centrale|\bsite\b", v, re.I):
        return ""
    v = v.replace("\u2011", "-")
    if v.isupper() or v.islower():
        v = re.sub(r"(?<=[ -])(Sur|Les|Le|La|En|De|Du|Lez)(?=[ -])", lambda m: m.group(0).lower(), v.title())
    return re.sub(r"^Le ", "au ", v) if v.startswith("Le ") else "à " + v


def _par(nom):
    return {"CEA": "le CEA", "ASNR": "l'ASNR"}.get(nom, nom)


def _phrase_electifs(electifs):
    cours = [_de(c) for c in electifs]
    return (f"Mon semestre de février à avril 2027 comprend {'les' if len(cours) > 1 else 'le'} cours {_liste(cours)}, "
            f"que je serais heureux de mettre en pratique dans votre équipe.")


def _paragraphes_nucleaire(offre, titre, periode):
    angles = _angles(offre)
    noms = [a[0] for a in angles]
    nom, surete = angles[0] if angles else ("l'ingénierie", False)
    donnees = "la donnée et les outils numériques" in noms[:2]
    organisation = "la gestion de projet" in noms[:2]
    technique = any(n in ("les matériaux", "le calcul", "le génie civil", "les systèmes électriques",
                          "l'expérimentation", "la sûreté") for n in noms[:2]) or not noms

    ville = _ville(offre)
    p1 = (f"Élève-ingénieur généraliste en 2e année à l'École Centrale de Lyon, je vous adresse ma candidature pour le "
          f"stage « {titre} », proposé {ville + ' ' if ville else ''}par {_par(offre['entreprise'])}. Je suis disponible pour "
          f"un stage de {periode}.")

    p2 = ["Je m'intéresse depuis longtemps à la production d'électricité."] + ([] if donnees else [EH2_COURT])
    p2.append(f"Le nucléaire est un sujet qui m'attire depuis toujours, et ce stage me permettrait de l'aborder par {nom}"
              + (", au service de la sûreté des installations." if surete else "."))
    p2.append(_phrase_electifs(cv_adapt.electifs(offre)))
    mission = _mission_nucleaire(offre)
    if mission:
        p2.append(f"Parmi les missions décrites, celle-ci retient particulièrement mon attention : « {mission} ».")

    p3 = []
    if donnees:
        p3.append(EH2_IA)
    if organisation:
        p3.append(ORGANISATION)
    if technique or not p3:
        p3.append(ACOUSTIQUE)
    if (technique or donnees) and not organisation:
        p3.append(NUMERIQUE)
    return [p1, " ".join(p2), " ".join(p3), f"{STELLANTIS} {ANGLAIS}",
            "Je serais heureux de vous présenter ma motivation lors d'un entretien.",
            "Je vous prie d'agréer, Madame, Monsieur, l'expression de mes salutations distinguées."]


def generer(offre, duree=None, domaine=None):
    """Renvoie la lettre sous forme de paragraphes (texte brut) et la compatibilité avec le profil.
    duree : 3 (mai – juillet) ou 6 mois ; par défaut, celle de l'offre. domaine : impose la phrase de motivation."""
    duree = duree or analyse.duree_conseillee(offre)
    periode, periode_courte = DUREES[duree]
    _, infos = cv_adapt.adapter(offre, public=True)
    th = offre.get("themes") or analyse.themes_offre(offre["titre"], offre.get("texte", ""))
    doms = offre.get("domaines") or analyse.domaines(th)
    titre = re.sub(r"^(stage|internship)\s*[:\-–]?\s*", "", cv_adapt.titre_propre(offre["titre"]), flags=re.I)
    titre = titre[:1].upper() + titre[1:]
    entreprise = offre["entreprise"]

    if (domaine or analyse.domaine_principal(doms)) == "nucleaire":
        return _lettre(titre, periode_courte, _paragraphes_nucleaire(offre, titre, periode)), infos

    paragraphes = [
        f"Élève-ingénieur généraliste en 2e année à l'École Centrale de Lyon, je vous adresse ma candidature pour "
        f"le stage « {titre} » au sein {_de(entreprise)}, pour une durée de {periode}."]

    missions = _missions_a_citer(offre, th)
    if missions:
        paragraphes.append("Les missions que vous décrivez, notamment "
                           + _liste([f"« {m} »" for m in missions]) + ", ont retenu mon attention.")
    else:
        paragraphes.append("Votre offre a retenu toute mon attention.")
    dom = domaine or analyse.domaine_principal(doms)
    if dom in MOTIVATION:
        paragraphes[-1] += " " + MOTIVATION[dom]
    if lies := cv_adapt.electifs_lies(offre):  # cités seulement s'ils correspondent vraiment à l'offre
        paragraphes[-1] += " " + _phrase_electifs(lies)

    # Les deux expériences du CV les plus proches de l'offre (trois si la troisième est aussi pertinente).
    def score(e):
        return sum(min(th.get(t, 0), 6) * p for t, p in e["themes"].items())
    classees = sorted(EXPERIENCES, key=lambda e: -score(e))
    choisies = [e for e in classees[:3] if score(e) > 0][:3]
    if len(choisies) == 3 and score(choisies[2]) < score(choisies[0]) / 2:
        choisies = choisies[:2]
    if len(choisies) < 2:
        choisies = (choisies + [e for e in EXPERIENCES[:2] if e not in choisies])[:2]
    paragraphes.append(" ".join(e["texte"] for e in choisies))

    # Apports réels de ces expériences, dans l'ordre d'importance pour l'offre.
    themes_exp = {t for e in choisies for t in e["themes"]}
    apports = []
    for t in sorted(themes_exp & set(APPORTS), key=lambda t: -th.get(t, 0)):
        if th.get(t, 0) and APPORTS[t] not in apports:
            apports.append(APPORTS[t])
        if len(apports) == 3:
            break
    if not apports:
        apports = [APPORTS["projet"], APPORTS["equipe"]]
    paragraphes[-1] += f" Ces expériences m'ont familiarisé avec {_liste(apports)}."

    paragraphes.append(f"Disponible pour un stage de {periode}, je serais heureux de vous "
                       "présenter plus en détail ma motivation lors d'un entretien.")
    paragraphes.append("Je vous prie d'agréer, Madame, Monsieur, l'expression de mes salutations distinguées.")

    return _lettre(titre, periode_courte, paragraphes), infos


def _lettre(titre, periode_courte, paragraphes):
    aujourd_hui = date.today()
    return {
        "objet": f"Candidature – Stage « {titre} » ({periode_courte})",
        "date": f"Le {aujourd_hui.day} {MOIS[aujourd_hui.month - 1]} {aujourd_hui.year}",
        "paragraphes": paragraphes,
    }
