# Saint-Louis Business Survival

Observatoire interactif de la survie des entreprises du secteur moderne de la région de Saint-Louis,
construit sur les résultats du rapport (Cox pondéré avec pénalisation de Firth, 119 entreprises, 23 fermetures).

## Lancer l'application (sur ton ordinateur)
```bash
pip install -r requirements.txt
streamlit run app.py          # interface web : http://localhost:8501
uvicorn api:app --reload      # API (optionnelle) : http://127.0.0.1:8000/docs
```

Habillage : thème « rapport institutionnel » (bleu marine #0F2B46, or #C9A227), titres serif,
cartes d'indicateurs plates, **navigation horizontale par onglets** : bande bleu marine pleine largeur,
collante au défilement, onglet actif souligné d'or, retour automatique en haut au changement de page,
sans emojis. Le thème Streamlit est complété par `.streamlit/config.toml` et la feuille de style de
`design.py` (polices chargées depuis Google Fonts, avec repli local sur Georgia/system sans-serif).

## Assistant Gemini (onglet Simulateur)
Le Simulateur intègre un assistant conversationnel (Google Gemini) qui répond aux questions sur les
résultats et propose des recommandations à partir de la simulation courante : profils A/B, survie
estimée par horizon (avec intervalles bootstrap), rapport de risques A/B et effets estimés du modèle.
Sous les questions suggérées, un **champ de saisie libre** (bouton « Envoyer » ou touche Entrée)
permet de poser n'importe quelle question. Les réponses sont générées : à relire, elles ne
remplacent pas l'analyse.

**Modèle choisi automatiquement** : l'assistant essaie les modèles récents (`gemini-3.8-flash`,
`gemini-3.6-flash`, …), puis interroge la liste des modèles réellement accessibles pour votre clé
(ListModels) jusqu'à ce qu'un modèle réponde ; le choix fonctionnel est mémorisé pour la session.
Pour forcer un modèle précis : variable d'environnement `GEMINI_MODELE` (ex. `gemini-3.8-flash`).

Trois façons de fournir la clé API (créée sur https://aistudio.google.com) :
1. **Interface** : cadre « Renseigner la clé API Gemini » dans le Simulateur (clé gardée en session).
2. **`​.streamlit/secrets.toml`** : `GEMINI_API_KEY = "votre clé"` (recommandé pour share.streamlit.io).
3. **Variable d'environnement** : `export GEMINI_API_KEY="votre clé"`.

La clé reste locale : elle n'est enregistrée nulle part et n'est transmise qu'à Google pour l'appel.

## Mettre en ligne (lien pour le jury)
1. Déposer ce dossier sur un dépôt GitHub.
2. Sur https://share.streamlit.io, « New app », choisir le dépôt et le fichier `app.py`.

## Contenu
| Fichier | Rôle |
|---|---|
| `app.py` | Application Streamlit : bandeau, onglets horizontaux, tableau de bord, Kaplan-Meier, simulateur A/B, assistant Gemini, comparaison des modèles |
| `design.py` | Habillage institutionnel (marine + or) : thème, barre d'onglets marine, cartes d'indicateurs, encadrés, style des graphiques et du chat |
| `assistant.py` | Assistant conversationnel Gemini : contexte (étude + simulation courante), appel API REST, gestion de la clé |
| `survie.py` | Moteur de prédiction : S(t\|x) = S0(t)^exp(x'b), bandes de confiance bootstrap |
| `api.py` | API FastAPI : `/predict`, `/compare`, `/model`, `/health` |
| `build_model.py` | Réestime le modèle depuis `data/modele_SL.csv` et régénère `data/model_results.json` |
| `data/entreprises.csv` | Base anonymisée (variables d'analyse, aucun identifiant) |
| `data/model_results.json` | Coefficients, bootstrap, risque de base, modèles binaires |

## Exemple d'appel API
```bash
curl -X POST http://127.0.0.1:8000/predict -H "Content-Type: application/json" \
  -d '{"effectif": 10, "secteur": "Services", "forme": "Entreprise_individuelle", "financement": "Autres_financements"}'
```

## Fidélité au rapport
`build_model.py` retrouve les coefficients du tableau 5.4 (−1,662 ; 1,750 ; 2,811 ; 1,837), les erreurs-types
bootstrap (0,714 ; 0,721 ; 0,798 ; 0,921), le Wald global (χ² = 29,32) et la log-vraisemblance pénalisée (−41,10).
Les p-values du logit, probit et gompit, ainsi que les métriques de validation croisée, sont reprises du rapport (tableaux 5.6 à 5.8).

## Limites
Résultats exploratoires : associations statistiques, pas effets causaux ; 23 fermetures seulement.
