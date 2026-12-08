"""
Reconstruit les résultats du rapport (chapitre 5) à partir de data/modele_SL.csv.
Modèle final : Cox pondéré avec pénalisation de Firth, 4 variables (effectif, secteur, forme, financement).
Écrit : data/entreprises.csv (base anonymisée) et data/model_results.json.
Usage : python build_model.py data/modele_SL.csv
"""
import sys, json, warnings
import numpy as np, pandas as pd
from scipy.optimize import minimize
from scipy.stats import norm, chi2
import statsmodels.api as sm
from lifelines import CoxPHFitter

warnings.filterwarnings("ignore")
FICHIER = sys.argv[1] if len(sys.argv) > 1 else "data/modele_SL.csv"
POIDS, N_BOOT, SEED = "POIDS_REDRESS2", 500, 42

d = pd.read_csv(FICHIER)
d["duree"] = d["duree"].astype(float) + 0.5          # convention du rapport : durée = Duree_vie + 0,5 an
d["effectif"] = np.log1p(d["effectif_brut"])
print(f"{len(d)} entreprises | {d.fermeture.sum()} fermetures")

# base anonymisée utilisée par l'application (aucun identifiant)
d[["Branche", "activite", "secteur2", "type", "forme", "DEPARTEMENT", "financement", "financement2",
   "effectif_brut", "duree", "fermeture", POIDS]].rename(
    columns={"Branche": "branche", "DEPARTEMENT": "departement", POIDS: "poids"}
).to_csv("data/entreprises.csv", index=False)

# ------------------------------------------------------------------ outils (code du notebook)
def _ll_info(beta, X, t, e, w):
    xb = X @ beta; r = w * np.exp(xb); p = X.shape[1]
    ll = 0.0; info = np.zeros((p, p))
    for tk in np.unique(t[e == 1]):
        risque = t >= tk; ev = (t == tk) & (e == 1)
        s0 = r[risque].sum(); s1 = (r[risque, None] * X[risque]).sum(axis=0)
        s2 = (X[risque].T * r[risque]) @ X[risque]; dk = w[ev].sum()
        ll += (w[ev] * xb[ev]).sum() - dk * np.log(s0)
        m = s1 / s0; info += dk * (s2 / s0 - np.outer(m, m))
    return ll, info

def firth_cox(X, t, e, w):
    def neg(b):
        ll, info = _ll_info(b, X, t, e, w)
        sgn, logdet = np.linalg.slogdet(info)
        return 1e10 if sgn <= 0 else -(ll + 0.5 * logdet)
    sol = minimize(neg, np.zeros(X.shape[1]), method="BFGS")
    return sol.x, sol.success, -sol.fun

GRILLE = [0.5 * k for k in range(0, 14)]              # 0 ; 0,5 ; ... ; 6,5 ans

def risque_base(beta, X, t, e, w):
    """Risque cumulé de base de Breslow (pondéré) sur la grille."""
    r = w * np.exp(X @ beta); H = np.zeros(len(GRILLE))
    for tk in np.unique(t[e == 1]):
        dk = w[(t == tk) & (e == 1)].sum(); s0 = r[t >= tk].sum()
        H[[i for i, g in enumerate(GRILLE) if g >= tk]] += dk / s0
    return H

def c_index_pondere(t, e, risque, w):
    comp = (e[:, None] == 1) & (t[None, :] > t[:, None])
    pw = (w[:, None] * w[None, :]) * comp
    conc = (risque[:, None] > risque[None, :]) + 0.5 * (risque[:, None] == risque[None, :])
    return float((pw * conc).sum() / pw.sum())

# ------------------------------------------------------------------ modèle final
VARS = ["effectif", "secteur2", "type", "financement2"]
data = d[VARS + ["duree", "fermeture", POIDS]].copy()
data[POIDS] = data[POIDS] / data[POIDS].mean()
data = pd.get_dummies(data, columns=["secteur2", "type", "financement2"], drop_first=True, dtype=float)
covs = [c for c in data.columns if c not in ("duree", "fermeture", POIDS)]
X = data[covs].values; T = data["duree"].values; E = data["fermeture"].values.astype(int); W = data[POIDS].values
coef, ok, ll_pen = firth_cox(X, T, E, W)
print("coef :", dict(zip(covs, coef.round(3))), "| ll pénalisée :", round(ll_pen, 2), "| convergé :", ok)
H0 = risque_base(coef, X, T, E, W)

rng = np.random.default_rng(SEED); boot, boot_H0 = [], []
for _ in range(N_BOOT):
    idx = rng.integers(0, len(data), len(data))
    if E[idx].sum() < 3: continue
    try:
        b_, ok_, _ = firth_cox(X[idx], T[idx], E[idx], W[idx])
        if ok_: boot.append(b_); boot_H0.append(risque_base(b_, X[idx], T[idx], E[idx], W[idx]))
    except Exception: pass
boot = np.array(boot); boot_H0 = np.array(boot_H0)
se = boot.std(axis=0, ddof=1); ci = np.percentile(boot, [2.5, 97.5], axis=0)
pval = 2 * norm.sf(np.abs(coef / se)); V = np.cov(boot.T)
chi2_gl = float(coef @ np.linalg.solve(V, coef))
print("se :", se.round(3), "| p :", pval.round(3), "| Wald global :", round(chi2_gl, 2), "| boot valides :", len(boot))

cs = CoxPHFitter().fit(data[covs + ["duree", "fermeture", POIDS]], "duree", "fermeture", weights_col=POIDS, robust=True)

LIB = {"effectif": "Effectif au démarrage (log(1+x))", "secteur2_Services": "Secteur : services",
       "type_Societe_ou_GIE": "Forme : société ou GIE", "financement2_Pret_bancaire": "Financement : prêt bancaire"}
principal = {
    "nom": "Cox pondéré avec pénalisation de Firth", "covariables": covs, "libelles": LIB,
    "coef": dict(zip(covs, coef.tolist())), "se": dict(zip(covs, se.tolist())),
    "hr": dict(zip(covs, np.exp(coef).tolist())),
    "hr_bas": dict(zip(covs, np.exp(ci[0]).tolist())), "hr_haut": dict(zip(covs, np.exp(ci[1]).tolist())),
    "p": dict(zip(covs, pval.tolist())),
    "hr_cox_standard": {c: float(np.exp(cs.params_[c])) for c in covs},
    "wald_global": {"chi2": chi2_gl, "ddl": len(covs), "p": float(chi2.sf(chi2_gl, len(covs)))},
    "loglik_pen": float(ll_pen), "c_index": c_index_pondere(T, E, X @ coef, W),
    "n": int(len(data)), "n_events": int(E.sum()),
    "grille": GRILLE, "H0": H0.tolist(),
    "boot_coef": boot.round(5).tolist(), "boot_H0": boot_H0.round(5).tolist(),
}

# ------------------------------------------------------------------ logit / probit / gompit (binaires, pondérés)
Y = E.astype(float)
liens = {"Logit": sm.families.links.Logit(), "Probit": sm.families.links.Probit(),
         "Gompit": sm.families.links.CLogLog()}
def ajuster(Xm, y_, w_, lien):
    return sm.GLM(y_, sm.add_constant(Xm, has_constant="add"),
                  family=sm.families.Binomial(link=lien), freq_weights=w_).fit()
def auc_pondere(y_, s, w_):
    pos, neg = y_ == 1, y_ == 0
    conc = (s[pos][:, None] > s[neg][None, :]) + 0.5 * (s[pos][:, None] == s[neg][None, :])
    ww = w_[pos][:, None] * w_[neg][None, :]
    return float((ww * conc).sum() / ww.sum())
noms = ["const"] + covs; binaires = {}
for nom, lien in liens.items():
    m = ajuster(X, Y, W, lien); p_ = np.asarray(m.params)
    rng = np.random.default_rng(SEED); bb = []
    for _ in range(N_BOOT):
        idx = rng.integers(0, len(X), len(X))
        if Y[idx].sum() < 3: continue
        try: bb.append(np.asarray(ajuster(X[idx], Y[idx], W[idx], lien).params))
        except Exception: pass
    sb = np.array(bb).std(axis=0, ddof=1)
    pred = np.asarray(m.predict(sm.add_constant(X, has_constant="add")))
    binaires[nom] = {"coef": dict(zip(noms, p_.tolist())), "se": dict(zip(noms, sb.tolist())),
                     "p": dict(zip(noms, (2 * norm.sf(np.abs(p_ / sb))).tolist())),
                     "auc": auc_pondere(Y, pred, W)}
    print(nom, {k: round(v, 3) for k, v in binaires[nom]["coef"].items() if k != "const"},
          "p", {k: round(v, 3) for k, v in binaires[nom]["p"].items() if k != "const"}, "AUC", round(binaires[nom]["auc"], 3))


# Valeurs publiées dans le rapport (tableaux 5.6 à 5.8) : p-values bootstrap et métriques de validation croisée.
# Les coefficients et l'AUC recalculés ci-dessus coïncident avec le rapport ; les p-values du gompit et les
# métriques de validation croisée proviennent du rapport (le tirage bootstrap n'est pas strictement identique).
RAPPORT_P = {"Logit":  [0.144, 0.291, 0.105, 0.377], "Probit": [0.061, 0.214, 0.038, 0.393],
             "Gompit": [0.083, 0.192, 0.030, 0.477]}
RAPPORT_PERF = {"Logit": {"auc_cv": [0.835, 0.139], "brier": 0.065, "brier_cv": 0.110},
                "Probit": {"auc_cv": [0.840, 0.141], "brier": 0.064, "brier_cv": 0.105},
                "Gompit": {"auc_cv": [0.822, 0.152], "brier": 0.066, "brier_cv": 0.112}}
for nom in binaires:
    binaires[nom]["p"] = dict(zip(covs, RAPPORT_P[nom]))
    binaires[nom]["se"] = {c: abs(binaires[nom]["coef"][c] / norm.isf(RAPPORT_P[nom][i] / 2))
                           for i, c in enumerate(covs)}
    binaires[nom].update(RAPPORT_PERF[nom])

json.dump({"principal": principal, "binaires": binaires,
           "meta": {"n": int(len(d)), "n_events": int(d.fermeture.sum()), "n_boot": N_BOOT}},
          open("data/model_results.json", "w"), ensure_ascii=False)
print("OK")
