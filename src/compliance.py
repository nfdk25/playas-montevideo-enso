"""Aptitud para baños según Decreto 226/25 (Art. 16), con enterococos fecales.

No apta si:
  (a) la media geométrica móvil de 5 muestras (en un período <= 40 días) supera 200 UFC/100 ml, y/o
  (b) una muestra puntual supera 500 UFC/100 ml.
Sólo se consideran días representativos (sin vertimientos por lluvia en las 24 h previas).

La regla se valida contra la media geométrica oficial publicada por la IM (ver validate_against_official).
"""
import numpy as np
import pandas as pd
from scipy.stats import gmean

from config import (ENT_MG5_LIMIT, ENT_SINGLE_LIMIT, MG5_WINDOW_SAMPLES,
                    MG5_MAX_SPAN_DAYS, FILE_MG_ENT)


def rolling_mg5(df: pd.DataFrame, var: str = "enterococos") -> pd.DataFrame:
    """Media geométrica de las últimas 5 muestras representativas, por punto."""
    rep = df[(df["tipo"] == "Representativo") & df[var].notna() & (df[var] > 0)].copy()
    rep = rep.sort_values(["punto", "fecha"])
    g = rep.groupby("punto", group_keys=False)
    rep["mg5"] = g[var].transform(
        lambda s: np.exp(np.log(s).rolling(MG5_WINDOW_SAMPLES).mean()))
    rep["mg5_desde"] = g["dia"].shift(MG5_WINDOW_SAMPLES - 1)
    rep["mg5_span_dias"] = (rep["dia"] - rep["mg5_desde"]).dt.days
    return rep


def evaluate_aptitude(df: pd.DataFrame) -> pd.DataFrame:
    ev = rolling_mg5(df, "enterococos")
    ev["ventana_valida"] = ev["mg5_span_dias"] <= MG5_MAX_SPAN_DAYS
    ev["falla_mg5"] = ev["ventana_valida"] & (ev["mg5"] > ENT_MG5_LIMIT)
    ev["falla_puntual"] = ev["enterococos"] > ENT_SINGLE_LIMIT
    ev["no_apta"] = ev["falla_mg5"] | ev["falla_puntual"]
    # Evaluable: hay ventana válida de 5 muestras o la muestra puntual ya falla
    ev["evaluable"] = ev["ventana_valida"] | ev["falla_puntual"]
    return ev


def aptitude_summary(ev: pd.DataFrame, by) -> pd.DataFrame:
    e = ev[ev["evaluable"]]
    out = e.groupby(by).agg(
        evaluaciones=("no_apta", "size"),
        pct_no_apta=("no_apta", "mean"),
        pct_falla_mg5=("falla_mg5", "mean"),
        pct_falla_puntual=("falla_puntual", "mean"),
        mg_enterococos=("enterococos", lambda s: gmean(s)),
    )
    for c in ("pct_no_apta", "pct_falla_mg5", "pct_falla_puntual"):
        out[c] = (out[c] * 100).round(1)
    out["mg_enterococos"] = out["mg_enterococos"].round(1)
    return out


def validate_against_official(df: pd.DataFrame, path=FILE_MG_ENT) -> pd.DataFrame:
    """Recalcula cada fila del archivo oficial de media geométrica y mide el error."""
    off = pd.read_csv(path, parse_dates=["fecha_desde", "fecha_hasta"])
    rep = df[(df["tipo"] == "Representativo") & df["enterococos"].notna()]
    rows = []
    for _, r in off.iterrows():
        s = rep[(rep["punto"] == r["desc_abreviada_punto"]) &
                (rep["dia"] >= r["fecha_desde"]) & (rep["dia"] <= r["fecha_hasta"])]
        s = s.sort_values("fecha").tail(MG5_WINDOW_SAMPLES)
        mine = gmean(s["enterococos"]) if len(s) == MG5_WINDOW_SAMPLES else np.nan
        rows.append({"punto": r["desc_abreviada_punto"], "fecha_hasta": r["fecha_hasta"],
                     "mg5_oficial": r["mg5"], "mg5_recalculada": mine})
    v = pd.DataFrame(rows)
    v["error_rel"] = (v["mg5_recalculada"] / v["mg5_oficial"] - 1).abs()
    return v
