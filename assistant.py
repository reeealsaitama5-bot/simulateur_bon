"""Assistant conversationnel du simulateur — recommandations via l'API Google Gemini.

Rôle : répondre aux questions de l'utilisateur sur les résultats et proposer des
recommandations, en s'ancrant dans (a) les résultats de l'étude (coefficients,
hazard ratios, effectifs) et (b) l'état courant de la simulation (profils A/B,
survie estimée par horizon, rapport de risques).

L'appel passe par l'API REST générique de Gemini : aucune dépendance
supplémentaire (requests est déjà fournie avec Streamlit). La clé API n'est
jamais enregistrée par l'application : elle est lue, par ordre de priorité,
dans la session (saisie dans l'interface), puis dans `.streamlit/secrets.toml`
(GEMINI_API_KEY), puis dans la variable d'environnement du même nom.
"""
import os

import requests
import streamlit as st

MODELES_PRIORITAIRES = ["gemini-3.8-flash", "gemini-3.6-flash", "gemini-3.5-flash",
                        "gemini-3.5-flash-lite", "gemini-2.5-flash"]
URL_MODELES = "https://generativelanguage.googleapis.com/v1beta/models?pageSize=200"
URL_APPEL = ("https://generativelanguage.googleapis.com/v1beta/models/"
             "{modele}:generateContent")
_EXCLUS = ("tts", "live", "image", "banana", "embedding", "aqa", "native-audio",
           "vision", "learnlm", "robotics")

_LIBELLES = {
    "Services": "services",
    "Autres_secteurs": "autres secteurs (commerce, production…)",
    "Entreprise_individuelle": "entreprise individuelle",
    "Societe_ou_GIE": "société ou GIE",
    "Autres_financements": "autres financements (fonds propres…)",
    "Pret_bancaire": "prêt bancaire",
}


def cle_api() -> str:
    """Clé Gemini disponible : session (saisie UI) > secrets.toml > environnement."""
    if st.session_state.get("_cle_gemini"):
        return str(st.session_state["_cle_gemini"]).strip()
    try:  # st.secrets lève une erreur si aucun fichier secrets.toml n'existe
        if "GEMINI_API_KEY" in st.secrets:
            return str(st.secrets["GEMINI_API_KEY"]).strip()
    except Exception:
        pass
    return (os.environ.get("GEMINI_API_KEY", "") or os.environ.get("GOOGLE_API_KEY", "")).strip()


def _pct(x, d=0):
    return f"{100 * x:.{d}f} %".replace(".", ",")


def _fr(x, d=3):
    return f"{x:.{d}f}".replace(".", ",")


def construire_contexte(M, profils, comparaison) -> str:
    """Message système : étude, effets estimés, simulation courante, consignes.

    profils = [(nom, profil_dict, resultat_predire), …] ;
    comparaison = sortie de survie.comparer().
    """
    effets = "\n".join(
        f"  - {M['libelles'][c]} : HR = {_fr(M['hr'][c])} "
        f"[{_fr(M['hr_bas'][c])} ; {_fr(M['hr_haut'][c])}], p = {_fr(M['p'][c])}"
        for c in M["covariables"])

    blocs = []
    for nom, p, r in profils:
        horizons = " ; ".join(
            f"à {h} an{'s' if int(h) > 1 else ''} : {_pct(v['S'])} "
            f"[{_pct(v['bas'])} – {_pct(v['haut'])}]"
            for h, v in r["horizons"].items())
        blocs.append(
            f"- Entreprise {nom} : effectif au démarrage {p['effectif']}, "
            f"{_LIBELLES.get(p['secteur'], p['secteur'])}, "
            f"{_LIBELLES.get(p['forme'], p['forme'])}, "
            f"{_LIBELLES.get(p['financement'], p['financement'])}. "
            f"Survie estimée {horizons}.")

    plus = "A" if comparaison["rr"] > 1 else "B"
    rr = comparaison["rr"] if comparaison["rr"] >= 1 else 1 / comparaison["rr"]

    return (
        "ÉTUDE (contexte fixe)\n"
        f"- Enquête sur la survie des entreprises du secteur moderne de la région de Saint-Louis : "
        f"{M['n']} entreprises suivies, {M['n_events']} fermetures observées, les autres entreprises, "
        "actives à la date de l'enquête, sont censurées à droite (5 ans révolus).\n"
        "- Méthode : modèle de Cox pondéré (poids de redressement) avec pénalisation de Firth, adaptée "
        "au faible nombre d'événements ; intervalles de confiance à 95 % par bootstrap (500 réplications) ; "
        f"indice de concordance c = {_fr(M['c_index'])}.\n"
        "- Effets estimés (HR > 1 : risque de fermeture plus élevé ; HR < 1 : risque plus faible) :\n"
        f"{effets}\n"
        "- Lecture des horizons : « survivre à h ans » = durée de vie ≥ h + 1 ; dernière fermeture "
        "observée à 5 ans : au-delà la courbe est plate et les valeurs peu informatives.\n"
        "\n"
        "SIMULATION ACTUELLE DE L'UTILISATEUR\n" + "\n".join(blocs) + "\n"
        f"- Comparaison : le profil {plus} présente un risque instantané de fermeture environ "
        f"{rr:.1f} fois supérieur à l'autre (rapport de risques A/B = {_fr(comparaison['rr'])}, "
        f"IC 95 % bootstrap [{_fr(comparaison['bas'])} ; {_fr(comparaison['haut'])}]).\n"
        "\n"
        "TON RÔLE\n"
        "Assistant analytique de cet observatoire : (1) recommandations concrètes pour améliorer la "
        "survie du ou des profils simulés, en t'appuyant sur les effets estimés ; (2) réponses aux "
        "questions sur l'interprétation des résultats et de la méthode.\n"
        "\n"
        "CONSIGNES DE RÉDACTION\n"
        "- Réponds toujours en français, sur un ton professionnel et sobre (style rapport institutionnel).\n"
        "- Utilise UNIQUEMENT les chiffres du contexte ci-dessus ; ne les modifie jamais ; n'invente "
        "aucune donnée absente.\n"
        "- Parle d'« associations statistiques », jamais de causalité ; rappelle brièvement que le "
        "nombre de fermetures est faible et les estimations exploratoires.\n"
        "- Si la question sort du périmètre (données absentes, conseil juridique ou financier précis), "
        "dis-le clairement et recentre sur l'interprétation statistique.\n"
        "- Format : réponse courte (200 mots au plus), puces ou phrases brèves, chiffres clés en gras "
        "(markdown)."
    )


def _score_modele(nom: str) -> int:
    """Ordre de préférence parmi les modèles découverts : flash d'abord, pro ensuite."""
    n = nom.lower()
    if "flash-lite" in n:
        return 3
    if "flash" in n:
        return 0
    if "pro" in n:
        return 2
    return 1


def _modeles_decouverts(cle: str):
    """Modèles réellement accessibles pour cette clé (ListModels, generateContent)."""
    try:
        rep = requests.get(URL_MODELES, headers={"x-goog-api-key": cle}, timeout=15)
        if rep.status_code != 200:
            return []
    except requests.RequestException:
        return []
    trouves = []
    for m in rep.json().get("models", []):
        actions = m.get("supportedGenerationMethods") or m.get("supportedActions") or []
        nom = (m.get("name") or "").split("/")[-1]
        if nom and "generateContent" in actions and not any(x in nom.lower() for x in _EXCLUS):
            trouves.append(nom)
    return sorted(trouves, key=_score_modele)


def _candidats(cle: str):
    """Ordre d'essai : modèle retenu cette session > GEMINI_MODELE > prioritaire > découverts."""
    noms = [str(st.session_state.get("_modele_gemini") or ""),
            os.environ.get("GEMINI_MODELE", "")]
    noms += MODELES_PRIORITAIRES
    noms += _modeles_decouverts(cle)
    vus, liste = set(), []
    for n in noms:
        n = (n or "").strip()
        if n and n not in vus:
            vus.add(n)
            liste.append(n)
    return liste


def _message_erreur(rep) -> str:
    detail = ""
    try:
        detail = rep.json().get("error", {}).get("message", "")
    except Exception:
        pass
    d = detail.lower()
    if rep.status_code == 400 and ("api key" in d or "api_key" in d):
        return "Clé API refusée par Google : vérifiez la clé saisie (Google AI Studio) puis renvoyez la question."
    if rep.status_code == 403:
        return "Accès refusé (code 403) : cette clé n'a pas les droits nécessaires pour ce modèle."
    if rep.status_code == 429:
        return "Quota de requêtes atteint (code 429) : attendez un instant puis renvoyez la question."
    if rep.status_code == 404:
        return "Modèle indisponible pour cette clé (code 404)."
    return f"Erreur de l'API Gemini (code {rep.status_code})."


def _post(cle: str, modele: str, corps: dict):
    """Un appel generateContent. Renvoie (texte, erreur) ; erreur porte un préfixe technique."""
    try:
        rep = requests.post(URL_APPEL.format(modele=modele), json=corps, timeout=90,
                            headers={"x-goog-api-key": cle, "Content-Type": "application/json"})
    except requests.RequestException:
        return "", "réseau:Connexion impossible à l'API Gemini (réseau indisponible ou délai dépassé)."
    if rep.status_code != 200:
        return "", f"{rep.status_code}:{_message_erreur(rep)}"
    try:
        candidats = rep.json().get("candidates", [])
        parties = candidats[0].get("content", {}).get("parts", []) if candidats else []
        texte = "".join(p.get("text", "") for p in parties).strip()
    except Exception:
        return "", "lecture:Réponse illisible renvoyée par l'API Gemini."
    return texte, ""


def interroger(cle: str, historique, contexte: str, limite: int = 12):
    """Appelle Gemini avec le contexte + l'historique récent. Renvoie (texte, erreur).

    Le modèle est choisi automatiquement : on essaie les modèles dans l'ordre
    (préférence session/environnement, puis liste prioritaire, puis les modèles
    réellement listés pour cette clé) jusqu'à obtenir une réponse ; le choix qui
    fonctionne est mémorisé pour la session. En cas d'échec, erreur contient un
    message lisible — sans jamais réafficher la clé.
    """
    echanges = historique[-limite:]
    base = {
        "systemInstruction": {"parts": [{"text": contexte}]},
        "contents": [
            {"role": "user" if m["role"] == "user" else "model",
             "parts": [{"text": m["content"]}]}
            for m in echanges
        ],
    }
    echec_404 = False
    for modele in _candidats(cle):
        texte, erreur = _post(cle, modele, {**base, "generationConfig": {"maxOutputTokens": 1200}})
        if erreur.startswith("400:") or (not erreur and not texte):
            # certains modèles récents refusent les paramètres de génération,
            # ou plafonnent la réponse : nouvel essai avec un corps minimal
            texte, erreur = _post(cle, modele, base)
        if erreur.startswith("404:"):
            echec_404 = True   # modèle indisponible pour cette clé : essai suivant
            continue
        if erreur.startswith("réseau:") or erreur.startswith("lecture:"):
            return "", erreur.split(":", 1)[1]
        if not erreur:
            st.session_state["_modele_gemini"] = modele
            if texte:
                return texte, ""
            return "", "Aucune réponse générée (contenu peut-être filtré par les garde-fous de Gemini)."
        return "", erreur.split(":", 1)[1]
    if echec_404:
        return "", ("Aucun modèle Gemini n'est accessible pour cette clé (code 404 sur tous les essais). "
                    "Vérifiez que la clé provient bien de Google AI Studio, réessayez dans quelques "
                    "minutes, ou forcez un modèle avec la variable d'environnement GEMINI_MODELE.")
    return "", "Connexion impossible à l'API Gemini."
