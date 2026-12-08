"""Saint-Louis Business Survival – observatoire interactif de la survie des entreprises.

Habillage institutionnel (marine + or) défini dans design.py : bandeau d'en-tête,
navigation horizontale par onglets, entêtes serif, cartes d'indicateurs plates,
encadrés éditoriaux et graphiques harmonisés.
Les calculs et l'interprétation statistique sont inchangés.
"""
import html

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
import streamlit as st
import streamlit.components.v1 as components
from lifelines import KaplanMeierFitter
from lifelines.statistics import multivariate_logrank_test

import assistant
import design
import survie

st.set_page_config(page_title="Saint-Louis Business Survival", page_icon="🏛️", layout="wide")
design.injecter()

MARINE, OR, BRIQUE = design.MARINE, design.OR, design.BRIQUE


@st.cache_data
def charger_donnees():
    return pd.read_csv("data/entreprises.csv")


@st.cache_data
def charger_modele():
    return survie.charger()


D, RES = charger_donnees(), charger_modele()
M = RES["principal"]

AVERT = ("<b>Lecture prudente.</b> Ces résultats décrivent des <b>associations statistiques</b>, pas des effets causaux. "
         f"Avec seulement <b>{M['n_events']} fermetures</b> sur {M['n']} entreprises, les estimations individuelles sont "
         "<b>exploratoires</b> et entourées d'une forte incertitude (voir les bandes de confiance).")

# -------------------------------------------------------------------------------------------- bandeau + navigation
st.markdown(
    '<div class="bandeau"><div>'
    '<div class="sur-titre">Observatoire</div>'
    '<div class="titre">Survie des entreprises — Saint-Louis</div>'
    '<div class="filet"></div>'
    '</div>'
    '<div class="devise">Pérennité des entreprises du secteur moderne — région de Saint-Louis.</div>'
    '</div>',
    unsafe_allow_html=True,
)

PAGES = ["Tableau de bord", "Courbes de survie", "Simulateur", "Modèles et robustesse"]
page = st.radio("Navigation", PAGES, horizontal=True, label_visibility="collapsed")

# Retour en haut de page au changement d'onglet : on désactive l'ancrage de
# défilement du navigateur (sinon il annule le scrollTo pendant le re-rendu),
# puis on remonte. Le nom de la page est intégré au script : l'iframe change
# d'arguments à chaque onglet, donc React la remonte et le JS se rejoue.
if st.session_state.get("_page") != page:
    st.session_state["_page"] = page
    components.html(
        f'<script data-page="{page}">'
        'var d = window.parent.document;'
        'if (!d.getElementById("style-sans-ancrage")) {'
        '  var s = d.createElement("style"); s.id = "style-sans-ancrage";'
        '  s.textContent = \'[data-testid="stMain"]{overflow-anchor:none}\';'
        '  d.head.appendChild(s); }'
        'var m = d.querySelector(\'[data-testid="stMain"]\');'
        'if (m) { m.scrollTo({ top: 0 }); }'
        '</script>',
        height=0,
    )


def pct(x, d=1):
    return f"{100 * x:.{d}f} %".replace(".", ",")


# -------------------------------------------------------------------------------------------- 1. TABLEAU DE BORD
if page == "Tableau de bord":
    design.entete("01 · Observatoire", "Tableau de bord de la survie des entreprises",
                  "Enquête auprès des entreprises du secteur moderne de la région de Saint-Louis.")

    n, f = len(D), int(D.fermeture.sum())
    med = (D[D.fermeture == 1].duree - 0.5).median()
    design.cartes_kpi([
        ("Entreprises étudiées", f"{n}", "secteur moderne, enquête régionale"),
        ("Fermetures observées", f"{f}", "sur la période de suivi"),
        ("Part de fermetures", pct(f / n), "taux brut, non pondéré"),
        ("Vie médiane des fermées", f"{med:.1f} ans".replace(".", ","), "durée observée des entreprises fermées"),
    ])
    design.encadre("Les effectifs et taux de cette page sont <b>bruts</b> (non pondérés). "
                   "Les modèles, eux, utilisent les poids de redressement.",
                   "note", "Rappel de lecture")

    groupes = {"Secteur d'activité": "activite", "Forme juridique": "type", "Mode de financement": "financement",
               "Département": "departement"}
    cl, cr = st.columns(2)
    choix = cl.selectbox("Répartition selon…", list(groupes))
    col = groupes[choix]
    t = D.groupby(col).agg(entreprises=("fermeture", "size"), fermetures=("fermeture", "sum")).reset_index()
    t["taux"] = t.fermetures / t.entreprises

    fig = px.bar(t, x=col, y="entreprises", color_discrete_sequence=[MARINE], text="entreprises",
                 labels={col: choix, "entreprises": "Entreprises"})
    fig.update_traces(textposition="outside", textfont=dict(size=12, color=MARINE),
                      marker_line_width=0, width=None)
    fig.update_yaxes(title="Entreprises")
    design.style_figure(fig, hauteur=350)
    cl.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})

    fig2 = px.bar(t, x=col, y="taux", color_discrete_sequence=[OR],
                  text=t.apply(lambda r: f"{r.taux * 100:.0f} % ({int(r.fermetures)}/{int(r.entreprises)})", axis=1),
                  labels={col: choix, "taux": "Taux de fermeture"})
    fig2.update_traces(textposition="outside", textfont=dict(size=11.5, color=MARINE), marker_line_width=0)
    fig2.update_yaxes(title="Taux de fermeture", tickformat=".0%")
    design.style_figure(fig2, hauteur=350)
    cr.plotly_chart(fig2, use_container_width=True, config={"displayModeBar": False})

    c1, c2 = st.columns(2)
    h = px.histogram(D, x="effectif_brut", nbins=20, color_discrete_sequence=[MARINE],
                     labels={"effectif_brut": "Effectif au démarrage"})
    h.update_traces(marker_line_width=0)
    h.update_yaxes(title="Entreprises")
    design.style_figure(h, titre="Effectif au démarrage", hauteur=330)
    c1.plotly_chart(h, use_container_width=True, config={"displayModeBar": False})

    dd = D.assign(statut=np.where(D.fermeture == 1, "Fermée", "Active (censurée)"))
    h2 = px.histogram(dd.assign(duree=dd.duree - 0.5), x="duree", color="statut", barmode="group", nbins=7,
                      color_discrete_map={"Fermée": BRIQUE, "Active (censurée)": MARINE},
                      labels={"duree": "Durée de vie observée (années)", "statut": ""})
    h2.update_traces(marker_line_width=0)
    h2.update_yaxes(title="Entreprises")
    design.style_figure(h2, titre="Durée de vie observée", hauteur=330)
    c2.plotly_chart(h2, use_container_width=True, config={"displayModeBar": False})

# -------------------------------------------------------------------------------------------- 2. COURBES DE SURVIE
elif page == "Courbes de survie":
    design.entete("02 · Estimation", "Courbes de survie de Kaplan-Meier",
                  "Probabilité qu'une entreprise soit encore en activité selon sa durée de vie — "
                  "estimation pondérée par les poids de redressement.")

    options = {"Ensemble": None, "Secteur (services / autres)": "secteur2", "Secteur détaillé": "activite",
               "Forme juridique": "type", "Financement": "financement2", "Département": "departement"}
    choix = st.selectbox("Comparer selon…", list(options))
    col = options[choix]

    fig = go.Figure()
    groupes = [("Ensemble", D)] if col is None else [(str(g), s) for g, s in D.groupby(col)]
    for i, (nom, s) in enumerate(groupes):
        kmf = KaplanMeierFitter().fit(s.duree - 0.5, s.fermeture, weights=s.poids / s.poids.mean(), label=nom)
        ci = kmf.confidence_interval_
        x = kmf.survival_function_.index
        coul = design.PALETTE[i % len(design.PALETTE)]
        fig.add_trace(go.Scatter(x=x, y=kmf.survival_function_.iloc[:, 0], mode="lines", line_shape="hv",
                                 name=f"{nom} (n={len(s)}, fermées={int(s.fermeture.sum())})",
                                 line=dict(color=coul, width=2.6)))
        if col is None:
            fig.add_trace(go.Scatter(x=list(x) + list(x[::-1]), y=list(ci.iloc[:, 1]) + list(ci.iloc[:, 0][::-1]),
                                     mode="lines", fill="toself", line=dict(width=0), marker=dict(size=0),
                                     fillcolor="rgba(15,43,70,0.12)", showlegend=False, hoverinfo="skip"))
    fig.update_xaxes(title="Durée de vie (années)")
    fig.update_yaxes(title="Probabilité de survie", range=[0, 1.02], tickformat=".0%")
    design.style_figure(fig, hauteur=470)
    st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})

    if col is not None:
        try:
            lr = multivariate_logrank_test(D.duree - 0.5, D[col].astype(str), D.fermeture,
                                           weights=(D.poids / D.poids.mean()))
            design.encadre(f"Test du log-rank pondéré : <b>p = {lr.p_value:.4f}</b>".replace(".", ","),
                           "cle", "Différence entre les groupes")
        except Exception:
            design.encadre("Test du log-rank indisponible pour ce regroupement.", "note", "Test du log-rank")
    design.encadre("Les groupes comptant peu de fermetures donnent des courbes instables : "
                   "lire les écarts avec prudence.", "alerte", "Lecture prudente")

# -------------------------------------------------------------------------------------------- 3. SIMULATEUR
elif page == "Simulateur":
    design.entete("03 · Projection", "Simulateur de survie — profils A / B",
                  "Renseignez le profil de deux entreprises : l'outil applique le <b>modèle de Cox-Firth estimé</b> "
                  "pour tracer leur courbe de survie et comparer leur risque de fermeture.")
    design.encadre(AVERT, "alerte", "Lecture prudente")

    def formulaire(cle, defaut):
        eff = st.number_input("Effectif au démarrage", 0, 200, defaut["eff"], key=f"eff{cle}")
        sec = st.selectbox("Secteur d'activité", list(survie.SECTEURS), index=defaut["sec"], key=f"sec{cle}")
        frm = st.selectbox("Forme juridique", list(survie.FORMES), index=defaut["frm"], key=f"frm{cle}")
        fin = st.selectbox("Mode de financement", list(survie.FINANCEMENTS), index=defaut["fin"], key=f"fin{cle}")
        return dict(effectif=int(eff), secteur=survie.SECTEURS[sec], forme=survie.FORMES[frm],
                    financement=survie.FINANCEMENTS[fin])

    ca, cb = st.columns(2)
    with ca:
        design.profil("A", "Entreprise A")
        A = formulaire("A", dict(eff=10, sec=1, frm=0, fin=0))
    with cb:
        design.profil("B", "Entreprise B")
        B = formulaire("B", dict(eff=2, sec=0, frm=1, fin=1))
    ic = st.toggle("Afficher les bandes de confiance à 95 % (bootstrap)", value=True)

    rA, rB = survie.predire(RES, **A), survie.predire(RES, **B)
    fig = go.Figure()
    for nom, r, coul, rgb in [("Entreprise A", rA, MARINE, "15,43,70"), ("Entreprise B", rB, OR, "201,162,39")]:
        if ic:
            fig.add_trace(go.Scatter(x=r["t"] + r["t"][::-1], y=r["S_haut"] + r["S_bas"][::-1],
                                     mode="lines", fill="toself", line=dict(width=0), marker=dict(size=0),
                                     fillcolor=f"rgba({rgb},0.13)", showlegend=False, hoverinfo="skip"))
        fig.add_trace(go.Scatter(x=r["t"], y=r["S"], mode="lines", line_shape="hv", name=nom,
                                 line=dict(color=coul, width=2.8)))
    fig.update_xaxes(title="Durée de vie (années)", range=[0, 6])
    fig.update_yaxes(title="Probabilité de survie estimée", range=[0, 1.02], tickformat=".0%")
    design.style_figure(fig, hauteur=450)
    st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})

    cmp_ = survie.comparer(RES, A, B)
    plus = "A" if cmp_["rr"] > 1 else "B"
    r_aff = cmp_["rr"] if cmp_["rr"] >= 1 else 1 / cmp_["rr"]

    def fmt_ic(v):
        """3 niveaux : 2 décimales, 4 décimales, puis notation × 10^n (le bloc est en HTML)."""
        if v >= 0.01:
            return f"{v:.2f}".replace(".", ",")
        if v >= 0.0001:
            return f"{v:.4f}".replace(".", ",")
        import math
        if v <= 0:
            return "0"
        n = math.floor(math.log10(v))
        mant = f"{v / 10 ** n:.1f}".replace(".", ",")
        return f"{mant} × 10<sup>{n}</sup>"

    corps = (f"Selon le modèle, le profil <b>{plus}</b> présente un risque instantané de fermeture "
             f"<b>{r_aff:.1f}".replace(".", ",") + " fois supérieur</b> à l'autre "
             f"(rapport de risques A/B = {fmt_ic(cmp_['rr'])} ; "
             f"IC 95 % bootstrap [{fmt_ic(cmp_['bas'])} ; {fmt_ic(cmp_['haut'])}]).")
    st.markdown(
        '<div class="encadre cle"><div class="titre-encadre">Comparaison des profils</div>'
        f'<div style="display:flex; align-items:center; gap:24px; flex-wrap:wrap;">'
        f'<div class="grande-valeur">× {str(round(r_aff, 1)).replace(".", ",")}</div>'
        f'<div style="flex:1; min-width:260px;">{corps}</div></div></div>',
        unsafe_allow_html=True,
    )
    if cmp_["bas"] <= 1 <= cmp_["haut"]:
        design.encadre("L'intervalle de confiance contient 1 : avec ces données, la différence entre A et B "
                       "n'est pas statistiquement établie.", "note", "Significativité")

    lignes = []
    for h_ in survie.HORIZONS:
        a, b = rA["horizons"][str(h_)], rB["horizons"][str(h_)]
        lignes.append({"Horizon": f"{h_} an" + ("s" if h_ > 1 else ""),
                       "Survie A": f"{pct(a['S'], 0)} [{pct(a['bas'], 0)} – {pct(a['haut'], 0)}]",
                       "Survie B": f"{pct(b['S'], 0)} [{pct(b['bas'], 0)} – {pct(b['haut'], 0)}]"})
    st.dataframe(pd.DataFrame(lignes), hide_index=True, use_container_width=True)
    st.caption("Entre crochets : intervalle de confiance à 95 % par bootstrap (500 réplications). "
               "Dernière fermeture observée à 5 ans : au-delà, la courbe est plate faute d'événements, "
               "les valeurs à 5 ans sont peu informatives.")

    # ---- Assistant IA (Gemini) : recommandations et questions sur les résultats
    design.sous_section("Assistant IA — recommandations et lecture des résultats")
    if not assistant.cle_api():
        design.encadre(
            "L'assistant conversationnel s'appuie sur l'API Google Gemini. Pour l'activer : "
            "saisissez votre clé dans le cadre ci-dessous, ou créez un fichier "
            "<b>.streamlit/secrets.toml</b> contenant <b>GEMINI_API_KEY = \"votre clé\"</b>, "
            "ou définissez la variable d'environnement <b>GEMINI_API_KEY</b>. "
            "La clé reste sur votre machine : elle n'est pas enregistrée par l'application.",
            "note", "Assistant à activer")
        with st.expander("Renseigner la clé API Gemini"):
            st.caption("Clé gratuite sur aistudio.google.com — conservée uniquement dans cette session de navigation.")
            _saisie = st.text_input("Clé API Gemini", type="password", key="_saisie_cle_gemini")
            if st.button("Activer l'assistant"):
                if _saisie.strip():
                    st.session_state["_cle_gemini"] = _saisie.strip()
                    st.rerun()
                st.warning("Saisissez une clé avant d'activer l'assistant.")
    else:
        st.caption("Recommandations et réponses ancrées dans les résultats de l'étude et la simulation "
                   "ci-dessus — propulsées par Google Gemini. Réponses générées, à relire.")
        cge, ccl = st.columns(2)
        if cge.button("Effacer la conversation"):
            st.session_state.pop("msgs_assistant", None)
            st.rerun()
        if st.session_state.get("_cle_gemini") and ccl.button("Modifier la clé API"):
            st.session_state.pop("_cle_gemini", None)
            st.rerun()

        if "msgs_assistant" not in st.session_state:
            st.session_state["msgs_assistant"] = []
        for msg in st.session_state["msgs_assistant"]:
            if msg["role"] == "user":
                st.markdown(f'<div class="bulle-client">{html.escape(msg["content"])}</div>',
                            unsafe_allow_html=True)
            else:
                with st.chat_message("assistant", avatar=":material/insights:"):
                    st.markdown(msg["content"])

        suggestions = ["Comment améliorer la survie de l'entreprise A ?",
                       "Pourquoi les risques de A et B diffèrent-ils ?",
                       "Jusqu'où se fier à ces estimations ?"]
        clic = None
        for col, q in zip(st.columns(3), suggestions):
            if col.button(q):
                clic = q

        # Saisie libre : champ intégré à la page (Entrée ou bouton « Envoyer »)
        with st.form("form-assistant", clear_on_submit=True):
            cq, cb = st.columns([4, 1])
            question = cq.text_input("Votre question", label_visibility="collapsed",
                                     placeholder="Saisissez votre propre question sur les résultats…")
            envoye = cb.form_submit_button("Envoyer")

        invite = clic or ((question or "").strip() if envoye else "")
        if invite:
            st.session_state["msgs_assistant"].append({"role": "user", "content": invite})
            with st.spinner("L'assistant consulte les résultats…"):
                contexte = assistant.construire_contexte(
                    M, [("A", A, rA), ("B", B, rB)], cmp_)
                texte, erreur = assistant.interroger(
                    assistant.cle_api(), st.session_state["msgs_assistant"], contexte)
            reponse = texte if texte else f"**Échec de l'appel.** {erreur}"
            st.session_state["msgs_assistant"].append({"role": "assistant", "content": reponse})
            st.rerun()

# -------------------------------------------------------------------------------------------- 4. MODÈLES
elif page == "Modèles et robustesse":
    design.entete("04 · Validation", "Résultats du modèle et robustesse",
                  "Modèle final : Cox pondéré avec pénalisation de Firth — comparaison avec les modèles "
                  "binaires de référence (logit, probit, gompit).")

    libs = M["libelles"]; covs = M["covariables"]
    tab = pd.DataFrame({
        "Variable": [libs[c] for c in covs], "Coef.": [M["coef"][c] for c in covs], "ET (bootstrap)": [M["se"][c] for c in covs],
        "HR": [M["hr"][c] for c in covs], "IC 95 % bas": [M["hr_bas"][c] for c in covs],
        "IC 95 % haut": [M["hr_haut"][c] for c in covs], "p (Wald)": [M["p"][c] for c in covs],
        "HR Cox standard": [M["hr_cox_standard"][c] for c in covs]})
    st.dataframe(tab.style.format({"Coef.": "{:.3f}", "ET (bootstrap)": "{:.3f}", "HR": "{:.3f}", "IC 95 % bas": "{:.3f}",
                                   "IC 95 % haut": "{:.3f}", "p (Wald)": "{:.3f}", "HR Cox standard": "{:.3f}"}),
                 hide_index=True, use_container_width=True)

    design.cartes_kpi([
        ("Test de Wald global", f"χ² = {M['wald_global']['chi2']:.2f}".replace(".", ","), "p < 0,001"),
        ("Concordance — échantillon", f"{M['c_index']:.3f}".replace(".", ","), "indice de concordance complet"),
        ("Concordance — validation croisée", "0,845 ± 0,119", "rapport (5 blocs × 20)"),
    ])

    fig = go.Figure()
    fig.add_trace(go.Scatter(x=[M["hr"][c_] for c_ in covs], y=[libs[c_] for c_ in covs], mode="markers",
                             marker=dict(color=MARINE, size=11),
                             error_x=dict(type="data", symmetric=False, color=MARINE, thickness=1.6, width=5,
                                          array=[M["hr_haut"][c_] - M["hr"][c_] for c_ in covs],
                                          arrayminus=[M["hr"][c_] - M["hr_bas"][c_] for c_ in covs])))
    fig.add_vline(x=1, line_dash="dash", line_color="#9CA3AF")
    fig.update_xaxes(type="log", title="Hazard ratio (échelle logarithmique) — IC 95 % bootstrap")
    fig.update_yaxes(autorange="reversed")
    design.style_figure(fig, hauteur=320)
    st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})
    st.caption("HR > 1 : risque de fermeture plus élevé. HR < 1 : effet protecteur. L'effectif est en log(1 + x) : "
               "un doublement de (1 + effectif) multiplie le risque par 2^coef.")

    design.sous_section("Comparaison avec les modèles binaires de référence")
    B = RES["binaires"]
    lignes = []
    for c_ in covs:
        l = {"Variable": libs[c_], "Cox (Firth)": f"{M['coef'][c_]:.3f} ({M['p'][c_]:.3f})"}
        for nom in B:
            l[nom] = f"{B[nom]['coef'][c_]:.3f} ({B[nom]['p'][c_]:.3f})"
        lignes.append(l)
    st.dataframe(pd.DataFrame(lignes), hide_index=True, use_container_width=True)
    st.caption("Coefficients (p-values). Les échelles diffèrent selon la fonction de lien : seuls les signes, "
               "la significativité et, avec prudence, l'ordre de grandeur du gompit sont comparables au Cox. "
               "Les modèles binaires ignorent la durée de suivi et la censure (96 entreprises sur 119).")

    z = pd.DataFrame({"Variable": [libs[c_] for c_ in covs], "Cox (Firth)": [M["coef"][c_] / M["se"][c_] for c_ in covs]})
    for nom in B:
        z[nom] = [B[nom]["coef"][c_] / B[nom]["se"][c_] for c_ in covs]
    design.sous_section("Statistiques z (coefficient / écart-type), indépendantes de l'échelle")
    st.dataframe(z.style.format({k: "{:.2f}" for k in z.columns[1:]}), hide_index=True, use_container_width=True)

    perf = pd.DataFrame({"Modèle": list(B), "AUC pondérée": [B[n]["auc"] for n in B],
                         "AUC (valid. croisée)": [f"{B[n]['auc_cv'][0]:.3f} ± {B[n]['auc_cv'][1]:.3f}" for n in B],
                         "Brier pondéré": [B[n]["brier"] for n in B], "Brier (valid. croisée)": [B[n]["brier_cv"] for n in B]})
    design.sous_section("Performance prédictive")
    st.dataframe(perf.style.format({"AUC pondérée": "{:.3f}", "Brier pondéré": "{:.3f}", "Brier (valid. croisée)": "{:.3f}"}),
                 hide_index=True, use_container_width=True)
    design.encadre("Le sens des effets est identique dans les quatre modèles ; la hiérarchie des intensités est la même.",
                   "note", "Conclusion de robustesse")

# -------------------------------------------------------------------------------------------- pied de page
st.markdown(
    f'<div class="pied-page"><b>Données.</b> {M["n"]} entreprises suivies · {M["n_events"]} fermetures '
    f"observées · 96 censurées à droite &nbsp;·&nbsp; <b>Modèle.</b> Cox pondéré avec pénalisation de Firth · "
    "inférence bootstrap (500 réplications).</div>",
    unsafe_allow_html=True,
)
