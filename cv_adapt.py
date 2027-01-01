"""CV de Maxence et compatibilité avec une offre (local, sans IA).

Le texte du CV est dans templates/cv.html ; data/cv.json décrit les mêmes éléments avec leurs thèmes et sert
au calcul de compatibilité. Seuls les électifs affichés changent d'une offre à l'autre."""
import copy
import re

import analyse
import stockage

# Électifs de 2e année choisis par Maxence : (nom, motif cherché dans l'offre, secteur qui suffit).
COURS = [
    ("ingénierie nucléaire", None, "nucleaire"),
    ("production et distribution de l'énergie", r"energ(?:y|ies?|etiques?)|utilities|electrique|reseaux? electriques?|electrotechni\w*|electricite|energies? renouvelables?|photovolta\w*|eolien\w*|hydraulique|turbines?|alternateurs?|production d.(?:energie|electricite)|transition energetique|smart.?grids?|raccordement|stockage d.energie", None),
    ("machine learning", r"machine learning|deep learning|intelligence artificielle|\bia\b|\bai\b|data scien\w+|apprentissage (?:automatique|statistique|profond)|reseaux? de neurones|big data|data analy\w+|python", None),
    ("mécanique des sols", r"geotechni\w*|mecanique des sols|genie civil|fondations? (?:profondes?|superficielles?|speciales?)|terrassement|beton|sismi\w*|ouvrages? d.art|tunnels?|barrages?", None),
    ("choix des matériaux", r"materiaux?|metallurgi\w*|soudage|soudures?|corrosion|fissur\w*|alliages?|aciers?|composites?|calculs? mecaniques?|mecanique|tuyauter\w*|grenaillage", None),
]


def electifs_lies(o):
    """Les électifs liés à l'offre, 3 au plus, du plus au moins présent (liste vide si aucun ne correspond)."""
    # Titre, but et missions seulement : la présentation de l'entreprise cite souvent des secteurs sans rapport.
    nettoyer = lambda s: re.sub(r"modeles? de fondations?", " ", analyse.norm(s))
    ti, te = nettoyer(o["titre"]), nettoyer(" ".join([o.get("but") or ""] + (o.get("missions") or [])))
    notes = []
    for i, (nom, rx, sect) in enumerate(COURS):
        n = 100 if sect and sect in (o.get("domaines") or {}) else 0
        if rx: n += 6 * len(re.findall(r"\b(?:" + rx + r")\b", ti)) + min(5, len(re.findall(r"\b(?:" + rx + r")\b", te)))
        if n >= 2: notes.append((-n, i, nom))
    if [x[2] for x in notes] == ["ingénierie nucléaire"]:
        notes.append((0, 1, COURS[1][0]))  # complément naturel d'une offre purement nucléaire
    return [x[2] for x in sorted(notes)][:3]


def electifs(o):
    """Électifs à afficher sur le CV : ceux liés à l'offre, sinon les 5."""
    return electifs_lies(o) or [c[0] for c in COURS]


def _themes_cv(cv):
    """Solidité de chaque thème dans le CV : nombre d'éléments, de puces et de logiciels qui l'illustrent."""
    t = {}
    for s in cv["sections"]:
        for it in s["items"]:
            for x in it["themes"] + [th for p in it["puces"] for th in p["themes"]]:
                t[x] = t.get(x, 0) + 1
    for l in cv["logiciels"]:
        for x in l["themes"]:
            t[x] = t.get(x, 0) + 1
    return t


def titre_propre(titre):
    """« STAGE - AMELIORATION CONTINUE H/F » → « Amelioration continue » : sans H/F ni mention « stage »."""
    t = re.sub(r"\(?\b[HF]\s*/\s*[HF]\b\)?|\(?\b[MF]\s*/\s*[FH]\b\)?", "", titre)
    t = re.sub(r"^\s*(stage|internship)\s*[-–:]\s*", "", t, flags=re.I)
    t = re.sub(r"^\s*suggestion\s*:\s*", "", t, flags=re.I)
    t = re.sub(r"^\s*stage de fin d.?[ée]tudes?\s*(/\s*(c[ée]sure|alternance))?\s*[-–:]\s*(sujet de stage\s*:\s*)?", "", t, flags=re.I)
    t = re.sub(r"\s*[-–]\s*(stage( de fin d.?[ée]tudes?)?|internship)\s*$", "", t, flags=re.I)
    t = re.sub(r"^\s*(stage|internship)\b(?!\s+(de|en|d'|dans)\b)[\s:–-]*", "", t, flags=re.I)
    t = re.sub(r"\(?\b(niveau )?bac ?\+ ?\d(\s*/\s*\+?\d)*\)?(\s*[-–:])?|\(?\b\d ?mois\b\)?", "", t, flags=re.I)
    t = re.sub(r"(^|[-–:]\s*)stage\s*[-–:]\s*|\s*[-–]\s*stage\s*$", "", t, flags=re.I)
    t = re.sub(r"\(\s*\)|\s*[-–]\s*(?=[-–])", "", t)
    t = re.sub(r"\s{2,}", " ", t).strip(" -–—:/")
    if t.isupper():
        t = t.capitalize()
    return t or titre


def adapter(offre=None, public=False):
    """Renvoie (cv, analyse) pour le gabarit cv.html. Le CV est celui de Maxence : seuls les électifs changent.
    public=True : sans coordonnées ni photo (site en ligne)."""
    cv = copy.deepcopy(stockage.lire("cv.json") if public else stockage.cv())
    cv.setdefault("contact", [])
    cv.setdefault("photo", None)
    cv["electifs"] = electifs(offre) if offre else [c[0] for c in COURS]
    if not offre:
        return cv, None

    th = offre.get("themes") or analyse.themes_offre(offre["titre"], offre.get("texte", ""))
    poids = {k: min(v, 6) for k, v in th.items()}
    themes_cv = _themes_cv(cv)
    communs = sorted((t for t in th if t in themes_cv), key=lambda t: -th[t])

    # Thèmes peu ou pas illustrés dans le CV (moins de 2 preuves).
    manquants = sorted((t for t in th if themes_cv.get(t, 0) < 2), key=lambda t: -th[t])
    total = sum(poids.values()) or 1
    adequation = round(100 * sum(v * min(1, themes_cv.get(k, 0) / 4) for k, v in poids.items()) / total)
    infos = {
        "adequation": adequation,
        "couverts": [analyse.THEMES[t][0] for t in communs[:6]],
        "manquants": [analyse.THEMES[t][0] for t in manquants],
        "conseils": _conseils(manquants, offre),
    }
    infos["profil"] = profil(offre, infos)
    return cv, infos


# Logiciels souvent demandés, et ceux réellement présents dans le CV.
OUTILS = {"python": "Python", "excel": "Excel", "powerpoint": "PowerPoint", "vba": "VBA", "sql": "SQL",
          "power ?bi": "Power BI", "tableau": "Tableau", "sap": "SAP", "dataiku": "Dataiku", "alteryx": "Alteryx",
          "java": "Java", "c\\+\\+": "C++", "julia": "Julia", "matlab": "MATLAB", "simulink": "Simulink",
          "ansys": "Ansys", "abaqus": "Abaqus", "comsol": "COMSOL", "catia": "CATIA", "solidworks": "SolidWorks",
          "autocad": "AutoCAD", "revit": "Revit", "labview": "LabVIEW", "qgis": "QGIS", "pvsyst": "PVsyst"}
OUTILS_CV = {"Excel", "PowerPoint", "MATLAB"}
NIVEAU_FIN_ETUDES = r"fin d.?etudes|derniere annee|bac ?\+ ?5|master 2|\bm2\b|cesure|futur(e)? diplome"


def profil(offre, infos):
    """Compatibilité de l'offre avec le profil : thèmes du CV, dates, niveau d'études et logiciels demandés."""
    t = analyse.norm(offre["titre"] + "\n" + offre.get("texte", ""))
    forts, attention = [], []
    if infos["couverts"]:
        forts.append("Ton CV illustre : " + ", ".join(infos["couverts"][:4]))
    if infos["manquants"]:
        attention.append("Peu ou pas présent dans ton CV : " + ", ".join(infos["manquants"][:4]))

    statut = offre.get("compat", {}).get("statut", "inconnu")
    note_dates = {"ok": 100, "proche": 60, "inconnu": 50, "long": 70, "ko": 0}[statut]
    if statut == "ok":
        forts.append("Dates compatibles avec 3 mois de mai à juillet 2027")
    elif statut == "ko":
        attention.append("Dates ou durée incompatibles")
    elif statut == "long":
        forts.append("Stage long (5-6 mois) : tu as dit que ça te convient, vérifie que l'école l'accepte")
    else:
        attention.append("Durée ou dates à confirmer avec l'entreprise")

    mois = offre.get("compat", {}).get("debut_mois")
    if statut != "ko" and mois in (1, 2, 3):
        attention.append(f"Début prévu en {('janvier', 'février', 'mars')[mois - 1]} : tu as cours jusqu'à fin avril, "
                         "demande si le début peut passer en mai")

    note_niveau = 100
    if re.search(NIVEAU_FIN_ETUDES, t):
        note_niveau = 30
        attention.append("Offre plutôt destinée à un stage de fin d'études / bac+5 : tu seras en 2e année")
    elif re.search(r"2e annee|2eme annee|deuxieme annee|bac ?\+ ?4|\bm1\b|assistant ingenieur|stage d.?application", t):
        forts.append("Niveau demandé : 2e année / bac+4, comme toi")

    demandes = [nom for rx, nom in OUTILS.items() if re.search(r"\b" + rx + r"(?!\w)", t)]
    if [n for n in demandes if n in OUTILS_CV]:
        forts.append("Logiciels demandés que tu maîtrises : " + ", ".join(n for n in demandes if n in OUTILS_CV))
    absents = [n for n in demandes if n not in OUTILS_CV]
    if absents:
        attention.append("Logiciels demandés absents de ton CV : " + ", ".join(absents))
    if re.search(r"anglais.{0,20}bilingue|bilingue.{0,20}anglais|bilingual", t):
        attention.append("Anglais bilingue demandé (tu es B2 – C1)")
    elif re.search(r"anglais (courant|professionnel)|fluent|english", t):
        forts.append("Anglais demandé : ton niveau B2 – C1 convient")

    score = round(0.6 * infos["adequation"] + 0.25 * note_dates + 0.15 * note_niveau - min(15, 5 * len(absents)))
    score = max(0, min(100, score))
    verdict = ("Très compatible" if score >= 70 else "Compatible" if score >= 55
               else "Partiellement compatible" if score >= 40 else "Peu compatible")
    return {"score": score, "verdict": verdict, "forts": forts, "attention": attention}


def _conseils(manquants, offre):
    c = []
    if "energie" in manquants:
        c.append("L'offre est centrée sur l'énergie, absente de ton CV : montre ton intérêt dans la lettre "
                 "(cours, lectures, projet perso sur la transition énergétique).")
    if "conseil" in manquants:
        c.append("Pour le conseil, insiste en entretien sur ta démarche du projet acoustique : "
                 "diagnostic → quantification → recommandations.")
    if any(t in manquants for t in ("mecanique", "simulation")):
        c.append("Cite les cours de Centrale (mécanique, modélisation) en lien avec l'offre dans ta lettre.")
    if "data" in manquants:
        c.append("Mentionne ton usage de MATLAB / Excel pour l'analyse de données.")
    if offre.get("compat", {}).get("statut") in ("inconnu", "proche"):
        c.append("Précise dès le premier message tes dates : 3 mois, de mai à juillet 2027.")
    return c
