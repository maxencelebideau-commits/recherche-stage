"""Analyse d'une offre : stage ou non, lieu, compatibilité avec mai–juillet 2027,
domaines, missions et but de l'offre."""
import re
import unicodedata

from bs4 import BeautifulSoup


def norm(s):
    """Minuscules, sans accents, espaces normalisés."""
    s = (s or "").replace("’", "'").replace("‘", "'")  # apostrophe typographique : « l’UX » ≠ « lux »
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()
    return re.sub(r"\s+", " ", s.lower()).strip()


def html_vers_texte(h):
    return BeautifulSoup(h or "", "html.parser").get_text("\n", strip=True)


# ---------------------------------------------------------------- stage ?

STAGE_RE = re.compile(r"\b(stage|stages|stagiaire|intern|internship|trainee|summer job)\b")
EXCLU_TITRE_RE = re.compile(
    r"\b(alternance|alternant|alternante|apprenti|apprentie|apprentissage|cdi|cdd|these|doctorat|phd|"
    r"post-?doc|freelance|doctoral)\b")
VIE_RE = re.compile(r"\bV\.?I\.?E\b")


def est_stage(titre, contrat="", debut_texte=""):
    t = norm(titre)
    if STAGE_RE.search(t):
        return True
    if EXCLU_TITRE_RE.search(t) or VIE_RE.search(titre or ""):
        return False
    if STAGE_RE.search(norm(contrat)):
        return True
    # Titre neutre ("Assistant ingénieur H/F") : on regarde le début du texte.
    return bool(re.search(r"\b(stage|stagiaire|internship)\b", norm(debut_texte)[:600]))


# ---------------------------------------------------------------- lieu

COMMUNES_92 = [
    "antony", "asnieres", "bagneux", "bois-colombes", "boulogne", "bourg-la-reine", "chatenay-malabry",
    "chatillon", "chaville", "clamart", "clichy", "colombes", "courbevoie", "fontenay-aux-roses", "garches",
    "gennevilliers", "issy", "la garenne-colombes", "le plessis-robinson", "levallois", "malakoff",
    "marnes-la-coquette", "meudon", "montrouge", "nanterre", "neuilly", "puteaux", "rueil", "saint-cloud",
    "sceaux", "sevres", "suresnes", "vanves", "vaucresson", "ville-d'avray", "villeneuve-la-garenne",
]
ZONE_RE = re.compile(r"\b(paris|la defense|hauts-de-seine|" + "|".join(re.escape(c) for c in COMMUNES_92) + r")\b")
CP_RE = re.compile(r"\b(75|92)\d{3}\b")
HORS_PARIS_RE = re.compile(r"saclay|massy|orsay|palaiseau|marne-la-vallee|velizy|guyancourt|saint-quentin-en-yvelines|"
                           r"essonne|yvelines|seine[- ]et[- ]marne|val[- ]d'oise|val[- ]de[- ]marne|"
                           r"seine[- ]saint[- ]denis|\((77|78|91|93|94|95)\)|\b(77|78|91|93|94|95)\d{3}\b|"
                           r"montigny.?le.?bretonneux|gif.sur.yvette|\blognes|villejuif|saint.denis\b|chatou|dam ile.de.france|"
                           r"bruyeres.le.chatel|poissy|champagne.sur.seine|voisins.le.bretonneux|creteil|montreuil\b(?!.juigne)|"
                           r"noisy|bobigny|cergy|evry|saint.ouen|montevrain")
# Sites hors Île-de-France, parfois rattachés par erreur au siège (92) dans la fiche.
HORS_IDF_RE = re.compile(r"cadarache|marcoule|saint.paul.lez.durance|grenoble|la hague|pierrelatte")


def lieu_statut(lieu, texte=""):
    """'ok' (Paris / 92), 'idf' (Île-de-France sans précision), 'region' (reste de l'Île-de-France),
    'inconnu' ou 'hors'."""
    l = norm(lieu).replace("\u2011", "-")
    if HORS_IDF_RE.search(l.split(",")[0]):
        return "hors"
    if l and HORS_PARIS_RE.search(l) and not re.search(r"\bparis\b(?!-saclay)", l.replace("paris-saclay", "")) \
            and "hauts-de-seine" not in l:
        return "region"
    if ZONE_RE.search(l) or CP_RE.search(l):
        return "ok"
    if "ile-de-france" in l or "ile de france" in l:
        return "idf"
    if l and l not in ("france", "fr", "remote", "teletravail"):
        return "hors"
    t = norm(texte[:4000])
    if ZONE_RE.search(t) or CP_RE.search(t):
        return "ok"
    return "inconnu"


LIEU_LABEL = {"ok": "Paris / 92", "idf": "Île-de-France", "inconnu": "Lieu non précisé",
              "region": "Île-de-France (hors Paris / 92)", "hors": "Ailleurs en France"}


# ---------------------------------------------------------------- dates / durée

MOIS = ["janvier", "fevrier", "mars", "avril", "mai", "juin", "juillet", "aout", "septembre", "octobre",
        "novembre", "decembre"]
MOIS_EN = ["january", "february", "march", "april", "may", "june", "july", "august", "september", "october",
           "november", "december"]
NOMBRES = {"un": 1, "deux": 2, "trois": 3, "quatre": 4, "cinq": 5, "six": 6, "sept": 7, "huit": 8, "neuf": 9,
           "dix": 10, "douze": 12, "two": 2, "three": 3, "four": 4, "five": 5}
N = r"(\d{1,2}|un|deux|trois|quatre|cinq|six|sept|huit|neuf|dix|douze|two|three|four|five)"


def _n(x):
    return int(x) if x.isdigit() else NOMBRES[x]


def durees(t):
    res = []
    for m in re.finditer(N + r"\s*(?:a|-|–|ou|/|to)\s*" + N + r"\s*(?:mois|months?)\b", t):
        lo, hi = _n(m.group(1)), _n(m.group(2))
        if 1 <= lo <= hi <= 12:
            res.append((lo, hi))
    t = re.sub(N + r"\s*(?:a|-|–|ou|/|to)\s*" + N + r"\s*(?:mois|months?)\b", " ", t)
    for m in re.finditer(r"\b" + N + r"\s*(?:mois|months?)\b(?! d.?experience)", t):
        n = _n(m.group(1))
        if 1 <= n <= 12:
            res.append((n, n))
    return res


def debut(t):
    """Mois de début mentionné (1-12) et année éventuelle."""
    noms = "|".join(MOIS + MOIS_EN)
    m = re.search(r"(?:debut|demarrage|a partir d(?:e |u |')|des|start(?:ing)?(?: date)?|disponible)\s*:?\s*(?:le |en |in |of )?"
                  r"(?:\d{1,2}(?:er)? )?(" + noms + r")\s*(20\d\d)?", t)
    if not m:
        m = re.search(r"\b(" + noms + r")\s+(2027)\b", t)
    if not m:
        s = re.search(r"\b(premier|1er|second|deuxieme|2e|2eme)\s+semestre\s+(20\d\d)", t)
        if s:
            return (1 if s.group(1) in ("premier", "1er") else 7), int(s.group(2))
        return None, None
    nom = m.group(1)
    mois = (MOIS.index(nom) if nom in MOIS else MOIS_EN.index(nom)) + 1
    return mois, (int(m.group(2)) if m.group(2) else None)


def compatibilite(titre, texte):
    """Compatibilité avec un stage de 3 mois (mai–juillet 2027) ou de 6 mois.
    statut : 'ok' (3 mois) | 'proche' | 'inconnu' | 'long' (stage de 5-6 mois, accepté aussi) | 'ko'."""
    t = norm(titre + "\n" + texte)
    officielle = re.search(r"duree du contrat : (\d+) mois", t)  # donnée par la fiche : prime sur le texte
    ds = [(int(officielle.group(1)),) * 2] if officielle else durees(t)
    notes = []
    if any(lo <= 3 <= hi for lo, hi in ds):
        statut = "ok"
    elif any(lo <= 4 and hi >= 2 for lo, hi in ds):
        statut = "proche"
    elif ds:
        statut = "long" if any(lo <= 7 for lo, _ in ds) else "ko"
    elif re.search(r"cesure|gap year|fin d.?etudes|\bpfe\b|\btfe\b|end of studies|final year", t):
        statut = "long"
        notes.append("Stage de fin d'études / césure (souvent 6 mois)")
    elif re.search(r"2e annee|2eme annee|deuxieme annee|assistant ingenieur|stage d.?application|stage d.?ete|"
                   r"summer intern|stage court", t):
        statut = "ok"
        notes.append("Stage court / 2e année")
    else:
        statut = "inconnu"
    if ds:
        lo, hi = min(d[0] for d in ds), max(d[1] for d in ds)
        notes.insert(0, f"Durée : {lo} mois" if lo == hi else f"Durée : {lo} à {hi} mois")

    mois, annee = debut(t)
    if mois:
        nom = MOIS[mois - 1].replace("fevrier", "février").replace("aout", "août").replace("decembre", "décembre")
        notes.append(f"Début : {nom}{' ' + str(annee) if annee else ''}")
        if not (4 <= mois <= 6) and statut == "ok":
            statut = "proche"
        if annee and annee < 2027 and statut in ("ok", "proche", "inconnu", "long"):
            statut = "ko"
    return {"statut": statut, "detail": " · ".join(notes), "debut_mois": mois}


COMPAT_LABEL = {"ok": "Compatible mai–juil.", "proche": "À vérifier (durée/date proche)",
                "inconnu": "Durée non précisée", "long": "Stage long (5-6 mois)", "ko": "Dates incompatibles"}


def duree_conseillee(offre):
    """Durée à annoncer dans la lettre et le CV : 6 mois si l'offre est un stage long, 3 mois sinon."""
    return 6 if (offre.get("compat") or {}).get("statut") == "long" else 3


# ---------------------------------------------------------------- domaines et thèmes

# Thèmes communs à l'analyse de l'offre et à l'adaptation du CV.
THEMES = {
    "energie": ("Énergie & transition", r"energ\w*|renouvelable\w*|solaire|photovolta\w*|eolien\w*|hydrogen\w*|hydrogene|"
                r"nucleaire|nuclear|reseaux? electrique\w*|electricite|electricity|power plant\w*|decarbon\w*|bas.carbone|"
                r"carbone|carbon|climat\w*|climate|batterie\w*|stockage d.energie|smart grid\w*|utilities|"
                r"efficacite energetique|transition energetique|gaz|biomasse|geothermi\w*|mobilite electrique"),
    "conseil": ("Conseil", r"conseil|consulting|consultant\w*|cabinet|strategi\w*|strategy|transformation|"
                r"benchmark\w*|recommandation\w*|etude\w* de marche|due diligence|business case|missions? clients?"),
    "industrie": ("Industrie & production", r"industri\w*|production|usine|manufactur\w*|assemblage|atelier|lean|"
                  r"amelioration continue|performance industrielle|ingenieur methodes|procedes? industriels?|"
                  r"automobile|maintenance|aeronauti\w*|ferroviaire"),
    "mecanique": ("Mécanique & conception", r"mecani\w*|mechanical|conception|design engineer|cao|cad|catia|"
                  r"solidworks|dimensionnement|structure\w*|materiaux|thermique|thermal|fluide\w*|elements finis|"
                  r"calcul\w*"),
    "qualite": ("Qualité", r"qualite|quality|non.conformit\w*|controle qualite|normes?|iso ?9001"),
    "logistique": ("Logistique & supply chain", r"logisti\w*|supply chain|stocks?|approvisionnement\w*|flux|achats|"
                   r"procurement"),
    "simulation": ("Simulation & modélisation", r"simulation\w*|modelisation\w*|modeling|modelling|numerique\w*|"
                   r"matlab|python|optimisation|optimization|calcul\w*"),
    "mesure": ("Mesures & essais", r"mesures?|essais?|instrumentation|tests?|experimentation\w*|campagne\w*"),
    "data": ("Analyse de données", r"donnees|data|analyse\w*|excel|tableau\w* de bord|dashboard\w*|reporting|power ?bi|"
             r"kpi\w*|indicateur\w*|statisti\w*"),
    "acoustique": ("Acoustique & vibrations", r"acousti\w*|vibration\w*|bruit"),
    "batiment": ("Bâtiment & infrastructures", r"batiment\w*|building\w*|construction|genie civil|infrastructure\w*|"
                 r"ouvrage\w*|btp|urbain\w*|ville\w*|immobilier"),
    "projet": ("Gestion de projet", r"gestion de projet|project management|pilotage|planning|coordination|coordonner|"
               r"pmo|suivi de projet|organisation|organiser"),
    "negociation": ("Négociation & relation fournisseurs", r"negociation\w*|negocier|contrats?|fournisseur\w*|"
                    r"commercial\w*"),
    "budget": ("Gestion budgétaire", r"budget\w*|financ\w*|couts?|chiffrage\w*|rentabilite"),
    "equipe": ("Travail en équipe", r"equipe\w*|team\w*|collaborat\w*|transverse\w*"),
    "terrain": ("Expérience terrain", r"terrain|chantier\w*|sur site|on site|field"),
    "communication": ("Communication", r"communication|presentation\w*|redaction|rediger|powerpoint|synthese"),
}
THEMES_RE = {k: re.compile(r"\b(" + v[1] + r")\b") for k, v in THEMES.items()}

# Secteurs proposés dans le filtre (et filtre de pertinence). Le nucléaire est calculé à part.
DOMAINES = {"energie": ["energie"], "conseil": ["conseil"],
            "industrie": ["industrie", "mecanique", "qualite", "logistique"]}
NUCLEAIRE_RE = re.compile(r"\b(nucleaires?|nuclear|electronucleaires?|epr ?2?|smr|radioprotection|neutroni\w+|"
                          r"radioacti\w+|radionucleides?|combustibles? (?:nucleaires?|irradies?|uses?)|cnpe|demantelement|"
                          r"actinides?|uranium|plutonium|"
                          r"reacteurs? (?:a eau|rapides?|de recherche|experimenta\w+)|chaudieres? nucleaires?)\b")
# Expressions qui suffisent à elles seules à classer l'offre dans le nucléaire.
NUCLEAIRE_FORT_RE = re.compile(r"\b(centrales? nucleaires?|filiere nucleaire|production nucleaire|surete nucleaire|"
                               r"centre nucleaire de production|programme epr ?2?|etudes nucleaires?)\b")
DOMAINE_LABEL = {"nucleaire": "Nucléaire", "energie": "Énergie", "conseil": "Conseil", "industrie": "Industrie / méca"}

HORS_SUJET_TITRE_RE = re.compile(
    r"\b(rh|ressources humaines|human resources|marketing|juriste|juridique|legal|comptab\w*|paie|payroll|"
    r"talent acquisition|recrut\w*|recruitment|graphiste|community manager|social media|assistant\w* de direction|"
    r"office manager|evenementiel|communication|e-commerce|graphistes?|graphisme|learning|relations? ecoles?|sales|"
    r"designer|ux|ui)\b")


def themes_offre(titre, texte):
    """Nombre d'occurrences de chaque thème (le titre compte triple)."""
    nt, nx = norm(titre), norm(texte)
    res = {}
    for k, rx in THEMES_RE.items():
        n = 3 * len(rx.findall(nt)) + len(rx.findall(nx))
        if n:
            res[k] = n
    return res


def domaines(themes, seuil=3):
    """Domaines nettement présents (une mention dans le titre suffit, elle compte triple)."""
    scores = {d: sum(themes.get(t, 0) for t in ts) for d, ts in DOMAINES.items()}
    return {d: s for d, s in scores.items() if s >= seuil}


def secteurs(titre, texte, themes, fixes=()):
    """Secteurs de l'offre : ceux de l'entreprise (fixes) et ceux nettement présents dans l'annonce."""
    n = 3 * len(NUCLEAIRE_RE.findall(norm(titre))) + len(NUCLEAIRE_RE.findall(norm(texte)))
    n += 2 * len(NUCLEAIRE_FORT_RE.findall(norm(texte)))
    doms = domaines(themes)
    if n >= 3 or "nucleaire" in fixes:
        doms = {"nucleaire": max(n, 3), **doms}
        doms.setdefault("energie", 3)  # le nucléaire fait partie de l'énergie
    for f in fixes:
        doms.setdefault(f, 3)
    return doms


def domaine_principal(doms):
    if not doms:
        return None
    return "nucleaire" if "nucleaire" in doms else max(doms, key=doms.get)


# Expressions techniques contenant un mot de la liste « hors sujet ».
FAUX_HORS_SUJET_RE = re.compile(r"(machine|deep|e-?) ?learning|protocoles? de communication|reseaux? de communication")
SCOLAIRE_RE = re.compile(r"\b(stage de (seconde|troisieme|3e|3eme|2nde)|stagiaire de (seconde|troisieme)|bts|bac pro|bac ?\+ ?[123])\b")


def pertinente(titre, doms):
    t = FAUX_HORS_SUJET_RE.sub(" ", norm(titre))
    return bool(doms) and not HORS_SUJET_TITRE_RE.search(t) and not SCOLAIRE_RE.search(t)


# ---------------------------------------------------------------- missions / but

MISSION_RE = re.compile(r"mission|taches|responsabilit|vos activites|ce que (vous ferez|tu feras)|votre role|ton role|"
                        r"your role|what you.ll do|responsibilities|descriptif du poste|description du poste|"
                        r"au sein de|le poste|the role|job description|vous serez amene|tu seras amene")
FIN_MISSION_RE = re.compile(r"profil|competences|qualifications|vous etes|tu es|requirements|who you are|"
                            r"pourquoi nous rejoindre|avantages|benefits|deroulement|processus|about us|qui sommes|"
                            r"votre formation|ce que nous|what we offer|informations compl|savoir.etre")


def _est_titre(el):
    txt = el.get_text(" ", strip=True)
    if not txt or len(txt) > 90:
        return False
    if el.name in ("h1", "h2", "h3", "h4", "h5", "h6"):
        return True
    if el.name in ("p", "div", "span") and el.find(["strong", "b"]) and len(el.find(["strong", "b"]).get_text(strip=True)) >= len(txt) - 3:
        return True
    return txt.endswith(":") and len(txt) < 70


def missions_et_but(description_html, max_puces=7):
    """Retourne (but, [missions]) extraits de la description."""
    soup = BeautifulSoup(description_html or "", "html.parser")
    for x in soup(["script", "style"]):
        x.decompose()
    blocs = [el for el in soup.find_all(["h1", "h2", "h3", "h4", "h5", "h6", "p", "li", "div"])
             if el.name != "div" or not el.find(["p", "li", "div", "h2", "h3", "h4"])]
    missions, but, dedans = [], "", False
    for el in blocs:
        txt = el.get_text(" ", strip=True)
        if not txt or (el.name != "li" and el.find_parent("li")) or txt.lstrip("-•–· ").strip() in missions:
            continue
        if _est_titre(el) and el.name != "li":
            n = norm(txt)
            if dedans and (FIN_MISSION_RE.search(n) or missions):
                if FIN_MISSION_RE.search(n):
                    break
            if MISSION_RE.search(n) and not FIN_MISSION_RE.search(n):
                dedans = True
                continue
        if dedans:
            if el.name == "li" or txt.startswith(("-", "•", "–", "·")):
                missions.append(txt.lstrip("-•–· ").strip())
            elif not but and 40 <= len(txt) <= 450:
                but = txt
            elif 30 <= len(txt) <= 300 and len(missions) < max_puces and but:
                missions.append(txt)
            if len(missions) >= max_puces:
                break
    if not missions:
        missions = [li.get_text(" ", strip=True) for li in soup.find_all("li")
                    if 25 <= len(li.get_text(" ", strip=True)) <= 300][:max_puces]
    if not but:
        for p in soup.find_all(["p", "div"]):
            txt = p.get_text(" ", strip=True)
            if 60 <= len(txt) <= 450 and not p.find(["p", "div", "li"]) and MISSION_RE.search(norm(txt)):
                but = txt
                break
    if not but and missions:
        but = missions[0]
    if not missions and not but:
        texte = soup.get_text(" ", strip=True)
        but = (texte[:400] + "…") if len(texte) > 400 else texte
    return but, missions[:max_puces]


def analyser(titre, lieu, description_html, contrat="", fixes=()):
    texte = html_vers_texte(description_html)
    th = themes_offre(titre, texte)
    doms = secteurs(titre, texte, th, fixes)
    but, missions = missions_et_but(description_html)
    return {
        "stage": est_stage(titre, contrat, texte),
        "lieu_statut": lieu_statut(lieu, texte),
        "compat": compatibilite(titre, texte),
        "themes": th,
        "domaines": doms,
        "pertinente": pertinente(titre, doms),
        "but": but,
        "missions": missions,
    }
