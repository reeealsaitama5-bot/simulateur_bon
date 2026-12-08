"""Moteur de prédiction : réutilise les résultats estimés du Cox-Firth pondéré (data/model_results.json)."""
import json
from pathlib import Path
import numpy as np

DATA = Path(__file__).parent / "data"
SECTEURS = {"Services": "Services", "Autres secteurs (commerce, production)": "Autres_secteurs"}
FORMES = {"Entreprise individuelle": "Entreprise_individuelle", "Société ou GIE": "Societe_ou_GIE"}
FINANCEMENTS = {"Autres financements (fonds propres, etc.)": "Autres_financements", "Prêt bancaire": "Pret_bancaire"}
HORIZONS = [1, 2, 3, 4, 5]


def charger(path=DATA / "model_results.json"):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _vecteur(covs, effectif, secteur, forme, financement):
    x = {"effectif": float(np.log1p(effectif)),
         "secteur2_Services": 1.0 if secteur == "Services" else 0.0,
         "type_Societe_ou_GIE": 1.0 if forme == "Societe_ou_GIE" else 0.0,
         "financement2_Pret_bancaire": 1.0 if financement == "Pret_bancaire" else 0.0}
    return np.array([x[c] for c in covs])


def _h0_a(grille, H0, t):
    """Risque cumulé de base en escalier : valeur au plus grand point de grille <= t."""
    i = np.searchsorted(grille, t, side="right") - 1
    return np.asarray(H0)[np.clip(i, 0, len(grille) - 1)]


def predire(res, effectif, secteur, forme, financement, ic=True):
    """Courbe S(t|x) = exp(-H0(t) * exp(x'b)), avec bande de confiance bootstrap à 95 %."""
    m = res["principal"]; covs = m["covariables"]
    x = _vecteur(covs, effectif, secteur, forme, financement)
    beta = np.array([m["coef"][c] for c in covs]); grille = np.array(m["grille"])
    lp = float(x @ beta)
    S = np.exp(-np.array(m["H0"]) * np.exp(lp))
    out = {"t": np.clip(grille - 0.5, 0, None).tolist(), "S": S.tolist(), "score": lp, "risque_relatif_vs_reference": float(np.exp(lp))}
    bb = np.array(m["boot_coef"]); bh = np.array(m["boot_H0"])
    Sb = np.exp(-bh * np.exp(bb @ x)[:, None])
    if ic:
        out["S_bas"] = np.percentile(Sb, 2.5, axis=0).tolist()
        out["S_haut"] = np.percentile(Sb, 97.5, axis=0).tolist()
    ih = [int(np.searchsorted(grille, h + 0.5, side="right") - 1) for h in HORIZONS]   # survie à h ans = Duree_vie >= h+1
    out["horizons"] = {str(h): {"S": float(S[i]), "bas": float(np.percentile(Sb[:, i], 2.5)),
                                "haut": float(np.percentile(Sb[:, i], 97.5))} for h, i in zip(HORIZONS, ih)}
    out["_Sb"] = Sb
    return out


def comparer(res, a, b):
    """Rapport de risques A/B avec IC bootstrap : exp(x_A'b - x_B'b)."""
    m = res["principal"]; covs = m["covariables"]
    xa, xb = _vecteur(covs, **a), _vecteur(covs, **b)
    beta = np.array([m["coef"][c] for c in covs]); bb = np.array(m["boot_coef"])
    d = bb @ (xa - xb)
    return {"rr": float(np.exp((xa - xb) @ beta)),
            "bas": float(np.exp(np.percentile(d, 2.5))), "haut": float(np.exp(np.percentile(d, 97.5)))}
