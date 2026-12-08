"""API statistique : lancer avec `uvicorn api:app --reload` puis ouvrir http://127.0.0.1:8000/docs"""
from typing import Literal
from fastapi import FastAPI
from pydantic import BaseModel, Field
import survie

app = FastAPI(title="Saint-Louis Business Survival API",
              description="Estimations issues du Cox pondéré avec pénalisation de Firth (119 entreprises, 23 fermetures). "
                          "Résultats exploratoires : associations statistiques, pas effets causaux.", version="1.0")
RES = survie.charger()


class Entreprise(BaseModel):
    effectif: int = Field(5, ge=0, le=200, description="Effectif au démarrage")
    secteur: Literal["Services", "Autres_secteurs"] = "Autres_secteurs"
    forme: Literal["Entreprise_individuelle", "Societe_ou_GIE"] = "Entreprise_individuelle"
    financement: Literal["Autres_financements", "Pret_bancaire"] = "Autres_financements"


@app.get("/health")
def health():
    return {"status": "ok", "n": RES["principal"]["n"], "fermetures": RES["principal"]["n_events"]}


@app.get("/model")
def modele():
    m = RES["principal"]
    return {"modele": m["nom"], "coefficients": m["coef"], "hazard_ratios": m["hr"],
            "ic95_hr": {c: [m["hr_bas"][c], m["hr_haut"][c]] for c in m["covariables"]}, "p_wald": m["p"]}


@app.post("/predict")
def predict(e: Entreprise):
    r = survie.predire(RES, e.effectif, e.secteur, e.forme, e.financement)
    return {"profil": e.model_dump(), "score_risque": r["score"],
            "survie_par_horizon_annees": r["horizons"],
            "courbe": {"t": r["t"], "S": r["S"], "S_bas": r["S_bas"], "S_haut": r["S_haut"]},
            "avertissement": "Estimation exploratoire (23 fermetures) ; association statistique, non causale."}


@app.post("/compare")
def compare(a: Entreprise, b: Entreprise):
    return survie.comparer(RES, a.model_dump(), b.model_dump())
