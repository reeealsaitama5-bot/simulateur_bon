"""Habillage institutionnel de l'application — thème « rapport officiel », marine + or.

Ce module centralise :
  • la palette (bleu marine #0F2B46, or #C9A227, encres et fonds ivoire) ;
  • la feuille de style injectée dans Streamlit (typographie serif pour les titres,
    cartes KPI plates, encadrés, navigation horizontale sobre, chat de l'assistant IA) ;
  • les aides de mise en page : entête de page, sous-section, cartes d'indicateurs,
    encadrés éditoriaux et style Plotly harmonisé.
"""
import streamlit as st

# ----------------------------------------------------------------------------- palette
MARINE = "#0F2B46"   # couleur primaire : titres, valeurs, barres principales
OR = "#C9A227"       # accent : filets, taux, mise en valeur
ENCRE = "#24303F"    # texte courant
GRIS = "#6B7280"     # textes secondaires
BRIQUE = "#9C4A2F"   # événement « fermeture », alertes discrètes
SABLE = "#F7F5F0"    # fond latéral / fonds doux
FILET = "#E7E2D8"    # bordures fines

PALETTE = [MARINE, OR, "#4A6B8A", "#7C8B6F", BRIQUE, "#6E6A5E"]

_CSS = """
@import url('https://fonts.googleapis.com/css2?family=Playfair+Display:wght@500;600;700&family=Inter:wght@400;500;600;700&display=swap');

:root {
  --marine: #0F2B46; --or: #C9A227; --encre: #24303F; --gris: #6B7280;
  --sable: #F7F5F0; --ivoire: #FBFAF7; --filet: #E7E2D8; --brique: #9C4A2F;
}

/* ---------------------------------------------------------------- base */
html, body, .stApp, .stMarkdown, p, li {
  font-family: 'Inter', 'Segoe UI', 'Helvetica Neue', sans-serif;
  color: var(--encre);
}
.stApp { background: #FFFFFF; }
.block-container { padding-top: 1.5rem; padding-bottom: 3.5rem; max-width: 1160px; }
h1, h2, h3, h4 { font-family: 'Playfair Display', Georgia, 'Times New Roman', serif; color: var(--marine); }
p { margin-bottom: .35rem; }
a { color: var(--marine); }
hr { border: none; border-top: 1px solid var(--filet); }

/* chrome Streamlit allégé (pas de bandeau latéral : entête natif masqué) */
[data-testid="stHeader"] { display: none !important; }
[data-testid="stToolbar"] { visibility: hidden; }
footer { visibility: hidden; }
[data-testid="stVerticalBlockBorderWrapper"] { border: none !important; }

/* ---------------------------------------------------------------- bandeau + navigation horizontale */
.bandeau {
  display: flex; justify-content: space-between; align-items: flex-end;
  gap: 18px; flex-wrap: wrap; padding-top: .5rem;
}
.bandeau .sur-titre {
  font-size: .68rem; letter-spacing: .18em; text-transform: uppercase;
  color: var(--or); font-weight: 700; margin-bottom: 2px;
}
.bandeau .titre {
  font-family: 'Playfair Display', Georgia, serif;
  font-size: 1.5rem; font-weight: 600; color: var(--marine);
  line-height: 1.2; margin: 1px 0 8px;
}
.bandeau .filet { width: 46px; height: 3px; background: var(--or); border-radius: 2px; }
.bandeau .devise {
  font-size: .78rem; color: #8A8375; line-height: 1.5;
  text-align: right; padding-bottom: 5px; max-width: 420px;
}

/* barre d'onglets sur fond bleu marine : bande pleine largeur, collante au défilement,
   onglet actif souligné d'or. Le sticky est posé sur stElementContainer (parent du widget) :
   c'est lui qui, dans Streamlit, dispose d'un bloc englobant assez haut pour rester collé.
   La bande déborde du conteneur central (100vw) et les onglets sont réalignés sur le
   contenu : max((100vw − 1160px)/2 ; 0) + 5rem (padding latéral du .block-container). */
[data-testid="stMain"] { overflow-x: hidden; }
[data-testid="stElementContainer"]:has(> [data-testid="stRadio"]) {
  position: sticky; top: 0; z-index: 950;
  background: var(--marine);
  border-bottom: 1px solid #081726;
  width: 100vw; min-width: 100vw; flex-shrink: 0;  /* flex item : sans min-width, il serait compressé */
  margin-left: calc((100% - 100vw) / 2);
}
[data-testid="stRadio"] {
  margin: 0; width: 100%;
  padding-left: calc(max((100vw - 1160px) / 2, 0px) + 5rem);
}
/* sous ~865 px, Streamlit réduit le padding du conteneur à 1rem : on s'aligne sur lui */
@media (max-width: 864px) {
  [data-testid="stRadio"] { padding-left: 1rem; }
}
[data-testid="stRadio"] [role="radiogroup"] {
  display: flex !important; flex-wrap: wrap; gap: 0 !important;
  align-items: stretch; width: 100%;
}
[data-testid="stRadio"] [role="radiogroup"] > div { display: flex; }
[data-testid="stRadio"] label[data-testid="stRadioOption"] {
  display: flex; align-items: center;
  padding: .7rem 1.05rem .62rem; margin: 0;
  border-bottom: 3px solid transparent; border-radius: 0;
  cursor: pointer;
  transition: color .12s ease, border-color .12s ease, background .12s ease;
}
/* pastille masquée : premier div interne de la rangée de contenu */
[data-testid="stRadio"] label[data-testid="stRadioOption"] > div > div:first-child {
  display: none !important;
}
[data-testid="stRadio"] label[data-testid="stRadioOption"] svg { display: none !important; }
[data-testid="stRadio"] label[data-testid="stRadioOption"] input[type="radio"] {
  position: absolute !important; opacity: 0 !important; width: 1px !important; height: 1px !important;
}
[data-testid="stRadio"] label[data-testid="stRadioOption"] div[data-testid="stMarkdownContainer"] p {
  font-size: .88rem; color: #C9D4E0; letter-spacing: .01em;
  white-space: nowrap; line-height: 1.2; margin: 0;
}
[data-testid="stRadio"] label[data-testid="stRadioOption"]:hover { background: rgba(255, 255, 255, .08); }
[data-testid="stRadio"] label[data-testid="stRadioOption"][data-selected="true"],
[data-testid="stRadio"] label[data-testid="stRadioOption"]:has(input:checked) {
  border-bottom: 3px solid var(--or);
}
[data-testid="stRadio"] label[data-testid="stRadioOption"][data-selected="true"] p,
[data-testid="stRadio"] label[data-testid="stRadioOption"]:has(input:checked) p {
  color: #FFFFFF; font-weight: 600;
}

.pied-page {
  margin-top: 2.8rem; padding-top: 12px; border-top: 1px solid var(--filet);
  font-size: .78rem; color: #8A8375; line-height: 1.55;
}
.pied-page b { color: var(--marine); font-weight: 600; }

/* ---------------------------------------------------------------- entêtes */
.kicker {
  font-size: .7rem; letter-spacing: .16em; text-transform: uppercase;
  color: var(--or); font-weight: 700;
}
.entete h1 {
  font-size: 2rem; font-weight: 600; line-height: 1.18;
  margin: 3px 0 0;
}
.filet-or { width: 64px; height: 3px; background: var(--or); margin: 12px 0 10px; border-radius: 2px; }
.entete .sous-titre { color: var(--gris); font-size: .97rem; max-width: 860px; margin: 0; }
.entete-bloc { margin-bottom: 1.5rem; }

.sous-section {
  font-family: 'Playfair Display', Georgia, serif;
  font-size: 1.24rem; font-weight: 600; color: var(--marine);
  margin: 1.7rem 0 .55rem; padding-bottom: 7px; border-bottom: 1px solid var(--filet);
  position: relative;
}
.sous-section::after {
  content: ""; position: absolute; left: 0; bottom: -2px;
  width: 44px; height: 2px; background: var(--or);
}

/* ---------------------------------------------------------------- cartes KPI */
.kpi-row { display: flex; gap: 14px; margin: 4px 0 20px; flex-wrap: wrap; }
.kpi {
  flex: 1 1 0; min-width: 150px;
  background: var(--ivoire); border: 1px solid var(--filet); border-top: 3px solid var(--or);
  border-radius: 0 0 6px 6px; padding: 13px 16px 11px;
}
.kpi-etiquette {
  font-size: .68rem; text-transform: uppercase; letter-spacing: .09em;
  color: var(--gris); font-weight: 600; line-height: 1.35;
}
.kpi-valeur {
  font-family: 'Playfair Display', Georgia, serif;
  font-size: 1.85rem; color: var(--marine); line-height: 1.12; margin-top: 5px; font-weight: 600;
}
.kpi-note { font-size: .74rem; color: #9CA3AF; margin-top: 3px; line-height: 1.4; }

/* ---------------------------------------------------------------- encadrés */
.encadre {
  border-radius: 0 6px 6px 0; padding: 13px 18px; margin: 8px 0 16px;
  font-size: .93rem; color: #374151; line-height: 1.55;
}
.encadre .titre-encadre {
  font-size: .7rem; text-transform: uppercase; letter-spacing: .11em;
  font-weight: 700; margin-bottom: 5px;
}
.encadre.note { background: var(--sable); border-left: 3px solid var(--marine); }
.encadre.note .titre-encadre { color: var(--marine); }
.encadre.alerte { background: #FAF4EE; border-left: 3px solid var(--brique); }
.encadre.alerte .titre-encadre { color: var(--brique); }
.encadre.cle { background: var(--marine); border-left: 3px solid var(--or); color: #DCE3EC; }
.encadre.cle .titre-encadre { color: #E3C766; }
.encadre.cle b { color: #FFFFFF; }
.encadre.cle .grande-valeur {
  font-family: 'Playfair Display', Georgia, serif;
  font-size: 2.3rem; color: #FFFFFF; line-height: 1; font-weight: 600;
}

/* ---------------------------------------------------------------- profils A/B */
.profil-entete {
  display: flex; align-items: center; gap: 10px;
  font-family: 'Playfair Display', Georgia, serif;
  font-size: 1.12rem; font-weight: 600; color: var(--marine);
  margin-bottom: 4px;
}
.medaillon {
  display: inline-flex; align-items: center; justify-content: center;
  width: 30px; height: 30px; border-radius: 50%;
  font-family: 'Inter', sans-serif; font-size: .82rem; font-weight: 700;
}
.medaillon.a { background: var(--marine); color: #FFF; }
.medaillon.b { background: var(--or); color: #FFF; }

/* ---------------------------------------------------------------- widgets */
div[data-baseweb="select"] > div,
div[data-baseweb="input"] {
  border: 1px solid #D8D2C4 !important; border-radius: 6px !important; box-shadow: none !important;
}
div[data-baseweb="select"] > div:hover, div[data-baseweb="input"]:hover { border-color: var(--marine) !important; }
[data-testid="stDataFrame"] { border: 1px solid var(--filet); border-radius: 6px; overflow: hidden; }
[data-testid="stCaptionContainer"], [data-testid="stTextCaption"] { color: var(--gris); }
.stRadio label { margin-bottom: 0; }

/* ---------------------------------------------------------------- assistant IA (chat Gemini) */
.bulle-client {
  width: fit-content; max-width: 78%; margin: 6px 0 14px auto;
  background: var(--marine); color: #FFFFFF;
  padding: 9px 14px; border-radius: 8px 8px 2px 8px;
  font-size: .92rem; line-height: 1.5; overflow-wrap: anywhere;
}
[data-testid="stChatMessage"] {
  background: var(--ivoire); border: 1px solid var(--filet); border-left: 3px solid var(--or);
  border-radius: 6px; padding: 10px 14px; margin-bottom: 14px;
}
[data-testid="stChatMessage"] [data-testid="stMarkdownContainer"] p,
[data-testid="stChatMessage"] [data-testid="stMarkdownContainer"] li {
  font-size: .92rem; line-height: 1.55;
}
[data-testid="stChatInput"] div[data-baseweb="input"]:focus-within {
  border-color: var(--marine) !important; box-shadow: none !important;
}
[data-testid="stBottom"], [data-testid="stBottomBlockContainer"] {
  background: #FFFFFF !important; box-shadow: none !important;
}
[data-testid="stBottom"] { border-top: 1px solid var(--filet); }
[data-testid="stButton"] button, .stButton button {
  border: 1px solid #D8D2C4 !important; border-radius: 6px !important;
  background: var(--ivoire) !important; color: var(--marine) !important;
  font-size: .8rem !important; font-weight: 500 !important;
  padding: .28rem .8rem !important; box-shadow: none !important;
}
[data-testid="stButton"] button:hover, .stButton button:hover {
  border-color: var(--or) !important; background: var(--sable) !important; color: var(--marine) !important;
}
[data-testid="stButton"] button:focus-visible, .stButton button:focus-visible {
  border-color: var(--marine) !important; box-shadow: none !important;
}
/* champ de saisie libre + bouton Envoyer de l'assistant */
div[data-baseweb="form"] { margin-top: 4px; }
[data-testid="stFormSubmitButton"] button {
  background: var(--marine) !important; border: 1px solid var(--marine) !important;
  color: #FFFFFF !important; border-radius: 6px !important;
  font-size: .85rem !important; font-weight: 600 !important;
  padding: .35rem 1.1rem !important; box-shadow: none !important;
  transition: background .12s ease, border-color .12s ease;
}
[data-testid="stFormSubmitButton"] button:hover {
  background: #1A3A5C !important; border-color: var(--or) !important; color: #FFFFFF !important;
}
[data-testid="stFormSubmitButton"] button:focus-visible {
  border-color: var(--or) !important; box-shadow: none !important;
}
"""

PLOTLY_FONT = "Inter, 'Segoe UI', sans-serif"
PLOTLY_TITRE = "'Playfair Display', Georgia, serif"


def injecter():
    """Injecte la feuille de style une seule fois, juste après st.set_page_config()."""
    st.markdown(f"<style>{_CSS}</style>", unsafe_allow_html=True)


# ----------------------------------------------------------------------------- aides de mise en page
def entete(kicker: str, titre: str, sous_titre: str = ""):
    """Entête de page : sur-titre doré, titre serif, filet d'or, sous-titre gris.

    Le HTML est émis sur une seule ligne : le parseur Markdown de Streamlit
    sinon isole les blocs indentés et affiche le code au lieu du rendu.
    """
    sous = f'<p class="sous-titre">{sous_titre}</p>' if sous_titre else ""
    st.markdown(
        f'<div class="entete-bloc"><div class="kicker">{kicker}</div>'
        f'<h1>{titre}</h1><div class="filet-or"></div>{sous}</div>',
        unsafe_allow_html=True,
    )


def sous_section(titre: str):
    """Intertitre de section : serif marine, filet fin et accent doré."""
    st.markdown(f'<div class="sous-section">{titre}</div>', unsafe_allow_html=True)


def cartes_kpi(items):
    """Rangée de cartes d'indicateurs plates. items = [(étiquette, valeur, note), …]."""
    blocs = []
    for etiquette, valeur, note in items:
        note_html = f'<div class="kpi-note">{note}</div>' if note else ""
        blocs.append('<div class="kpi">'
                     f'<div class="kpi-etiquette">{etiquette}</div>'
                     f'<div class="kpi-valeur">{valeur}</div>'
                     f'{note_html}</div>')
    st.markdown(f'<div class="kpi-row">{"".join(blocs)}</div>', unsafe_allow_html=True)


def encadre(html: str, genre: str = "note", titre: str = ""):
    """Encadré éditorial : « note » (ivoire/marine), « alerte » (brique), « cle » (marine plein)."""
    titre_html = f'<div class="titre-encadre">{titre}</div>' if titre else ""
    st.markdown(f'<div class="encadre {genre}">{titre_html}{html}</div>', unsafe_allow_html=True)


def profil(cle: str, nom: str):
    """Titre de bloc A/B sans emoji : médaillon + nom serif."""
    st.markdown(f'<div class="profil-entete"><span class="medaillon {cle.lower()}">{cle}</span>{nom}</div>',
                unsafe_allow_html=True)


# ----------------------------------------------------------------------------- style Plotly
def style_figure(fig, titre: str = "", hauteur: int = 380, legende_h: bool = True):
    """Applique le gabarit institutionnel à une figure Plotly (fond blanc, grille légère).

    NB : dans Plotly ≥ 6, trace.showlegend vaut None tant qu'il n'est pas fixé
    explicitement — la détection des traces à légende doit traiter None comme « visible ».
    La légende est épinglée au bas du conteneur (yref="container") pour éviter tout
    chevauchement avec le titre de l'axe, quelle que soit la hauteur du graphique.
    """
    legend_traces = [tr for tr in fig.data if getattr(tr, "showlegend", None) is not False]
    has_legend = legende_h and (len(legend_traces) >= 2 or (len(legend_traces) == 1 and len(fig.data) >= 2))
    fig.update_layout(
        template="plotly_white",
        font=dict(family=PLOTLY_FONT, size=12.5, color="#374151"),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        height=hauteur,
        margin=dict(l=10, r=10, t=46 if titre else 16, b=56 if has_legend else 10),
        colorway=PALETTE,
    )
    if titre:
        fig.update_layout(title=dict(
            text=titre, x=0, xanchor="left", y=0.97,
            font=dict(family=PLOTLY_TITRE, size=17, color=MARINE)))
    if has_legend:
        fig.update_layout(legend=dict(
            orientation="h", yref="container", xref="container",
            yanchor="bottom", y=0, xanchor="left", x=0,
            bgcolor="rgba(0,0,0,0)", font=dict(size=11.5, color="#374151"),
            itemclick=False, itemdoubleclick=False))
    fig.update_xaxes(gridcolor="#ECE8DE", zeroline=False, linecolor="#D8D2C4",
                     ticks="outside", tickcolor="#D8D2C4", ticklen=4)
    fig.update_yaxes(gridcolor="#ECE8DE", zeroline=False, linecolor="#D8D2C4",
                     ticks="outside", tickcolor="#D8D2C4", ticklen=4)
    fig.update_traces(hoverlabel=dict(bgcolor=MARINE, bordercolor=MARINE,
                                      font=dict(color="white", size=12.5)))
    return fig


def tracer(fig, **kwargs):
    """st.plotly_chart avec le rendu épuré (barre d'outils masquée)."""
    kwargs.setdefault("config", {"displayModeBar": False})
    st.plotly_chart(fig, use_container_width=True, **kwargs)
