"""Tests estadísticos: lluvia vs sin lluvia, coliformes vs enterococos, ENSO vs salinidad/cianobacterias."""
import numpy as np
import pandas as pd
import statsmodels.api as sm
import statsmodels.formula.api as smf
from scipy import stats

from config import RAIN_COMPARISON_FROM_YEAR, BLOOM_MONTHS, ENT_SINGLE_LIMIT

MAIN_PHASES = ["La Niña", "Neutral", "El Niño"]


def bootstrap_ci(x, func=np.mean, n=5000, seed=42):
    rng = np.random.default_rng(seed)
    x = np.asarray(x)
    bs = [func(rng.choice(x, len(x), replace=True)) for _ in range(n)]
    return np.percentile(bs, [2.5, 97.5])


# ---------------------------------------------------------------- lluvia
def rain_effect(df: pd.DataFrame, var: str) -> dict:
    """Compara muestras con lluvia (No Representativo) vs sin lluvia.

    - Descriptivo: media geométrica y % > 500 UFC.
    - Mann-Whitney U sobre valores.
    - OLS log10(var) ~ lluvia + punto + mes + año, con errores agrupados por día de muestreo
      (todos los puntos de un mismo día comparten la lluvia -> no son independientes).
    """
    d = df[(df["anio"] >= RAIN_COMPARISON_FROM_YEAR) & df[var].notna() & (df[var] > 0)].copy()
    dry, wet = d.loc[~d["lluvia"], var], d.loc[d["lluvia"], var]
    gm = lambda s: float(stats.gmean(s))
    u = stats.mannwhitneyu(wet, dry, alternative="greater")
    model = smf.ols(f"log_{var} ~ lluvia + C(punto) + C(mes) + C(anio)", data=d).fit(
        cov_type="cluster", cov_kwds={"groups": d["dia"].factorize()[0]})
    b = model.params["lluvia[T.True]"]
    lo, hi = model.conf_int().loc["lluvia[T.True]"]
    return {
        "variable": var,
        "n_sin_lluvia": int(len(dry)), "n_con_lluvia": int(len(wet)),
        "mg_sin_lluvia": round(gm(dry), 1), "mg_con_lluvia": round(gm(wet), 1),
        "ratio_mg_crudo": round(gm(wet) / gm(dry), 2),
        "pct_sobre_500_sin": round((dry > ENT_SINGLE_LIMIT).mean() * 100, 1),
        "pct_sobre_500_con": round((wet > ENT_SINGLE_LIMIT).mean() * 100, 1),
        "mannwhitney_p": float(u.pvalue),
        "ratio_ajustado": round(10 ** b, 2),
        "ratio_ajustado_ic95": [round(10 ** lo, 2), round(10 ** hi, 2)],
        "ols_p": float(model.pvalues["lluvia[T.True]"]),
        "n_dias_cluster": int(d["dia"].nunique()),
    }


def rain_by_point(df: pd.DataFrame, var: str = "enterococos") -> pd.DataFrame:
    d = df[(df["anio"] >= RAIN_COMPARISON_FROM_YEAR) & df[var].notna() & (df[var] > 0)]
    t = (d.groupby(["punto", "playa", "costa", "lluvia"])[var]
         .agg(lambda s: stats.gmean(s)).unstack("lluvia"))
    t.columns = ["mg_sin_lluvia", "mg_con_lluvia"]
    t["ratio"] = t["mg_con_lluvia"] / t["mg_sin_lluvia"]
    return t.round(1).sort_values("mg_con_lluvia", ascending=False).reset_index()


# ---------------------------------------------------------------- coliformes vs enterococos
def fecal_indicator_agreement(df: pd.DataFrame) -> dict:
    d = df.dropna(subset=["log_enterococos", "log_coliformes"])
    rho, p = stats.spearmanr(d["log_coliformes"], d["log_enterococos"])
    out = {"n_pares": int(len(d)), "spearman_rho": round(float(rho), 3), "p": float(p)}
    for flag, name in ((False, "sin_lluvia"), (True, "con_lluvia")):
        s = d[d["lluvia"] == flag]
        out[f"rho_{name}"] = round(float(stats.spearmanr(s["log_coliformes"], s["log_enterococos"])[0]), 3)
    out["ratio_mediano_col_ent"] = round(float((d["coliformes"] / d["enterococos"]).median()), 2)
    return out


# ---------------------------------------------------------------- ENSO vs salinidad
def monthly_salinity(df: pd.DataFrame) -> pd.DataFrame:
    """Anomalía mensual de salinidad (promedio entre puntos) + ONI del mes."""
    m = (df.dropna(subset=["sal_anom"]).groupby("periodo")
         .agg(sal_anom=("sal_anom", "mean"), salinidad=("salinidad", "mean"),
              n=("sal_anom", "size"), oni=("oni", "first"), fase=("fase", "first"))
         .reset_index())
    return m


def salinity_by_phase(m: pd.DataFrame) -> dict:
    mm = m[m["fase"].isin(MAIN_PHASES)]
    groups = [mm.loc[mm["fase"] == f, "sal_anom"] for f in MAIN_PHASES]
    kw = stats.kruskal(*groups)
    nino, nina = groups[2], groups[0]
    mw = stats.mannwhitneyu(nino, nina, alternative="two-sided")
    desc = {f: {"meses": int(len(g)), "anom_media_psu": round(float(g.mean()), 2),
                "ic95": [round(float(v), 2) for v in bootstrap_ci(g)]}
            for f, g in zip(MAIN_PHASES, groups)}
    return {"por_fase": desc, "kruskal_p": float(kw.pvalue),
            "nino_vs_nina_mannwhitney_p": float(mw.pvalue),
            "diferencia_nino_menos_nina_psu": round(float(nino.mean() - nina.mean()), 2)}


def salinity_oni_lags(df: pd.DataFrame, oni: pd.DataFrame, max_lag: int = 6) -> pd.DataFrame:
    """Pendiente de anomalía mensual de salinidad vs ONI(t - lag), con errores HAC (Newey-West)
    para la autocorrelación de la serie mensual."""
    base = (df.dropna(subset=["sal_anom"]).groupby("periodo")["sal_anom"].mean().reset_index())
    rows = []
    for lag in range(max_lag + 1):
        o = oni[["periodo", "oni"]].copy()
        o["periodo"] = o["periodo"] + lag
        x = base.merge(o, on="periodo").dropna()
        fit = sm.OLS(x["sal_anom"], sm.add_constant(x["oni"])).fit(
            cov_type="HAC", cov_kwds={"maxlags": 6})
        rho = stats.spearmanr(x["oni"], x["sal_anom"])[0]
        rows.append({"lag_meses": lag, "n_meses": len(x),
                     "pendiente_psu_por_unidad_oni": round(fit.params["oni"], 2),
                     "ic95_bajo": round(fit.conf_int().loc["oni", 0], 2),
                     "ic95_alto": round(fit.conf_int().loc["oni", 1], 2),
                     "p_hac": fit.pvalues["oni"], "spearman_rho": round(rho, 3)})
    return pd.DataFrame(rows)


# ---------------------------------------------------------------- ENSO vs aptitud en temporada de playa
SUMMER_MONTHS = [12, 1, 2, 3]


def summer_aptitude_enso(ev: pd.DataFrame, oni: pd.DataFrame):
    """% de evaluaciones 'no apta' en temporada de playa (dic-mar), por verano y por fase ENSO.

    Verano t = dic(t-1) a mar(t). La fase del verano es la del ONI medio dic-mar
    (>= 0.5 El Niño, <= -0.5 La Niña). Se excluye el verano 2011 (falta dic-2010).
    """
    e = ev[ev["evaluable"] & ev["mes"].isin(SUMMER_MONTHS)].copy()
    e["verano"] = np.where(e["mes"] == 12, e["anio"] + 1, e["anio"])
    o = oni.copy()
    o["mes"] = o["periodo"].dt.month
    o = o[o["mes"].isin(SUMMER_MONTHS)]
    o["verano"] = np.where(o["mes"] == 12, o["periodo"].dt.year + 1, o["periodo"].dt.year)
    oni_v = o.groupby("verano")["oni"].mean()
    t = e.groupby("verano").agg(evaluaciones=("no_apta", "size"), pct_no_apta=("no_apta", "mean"))
    t["pct_no_apta"] = t["pct_no_apta"] * 100  # sin redondear: los promedios por fase se calculan sobre esto
    t["oni_verano"] = oni_v.round(2)
    t = t[t.index > 2011].dropna(subset=["oni_verano"])
    t["fase_verano"] = np.where(t["oni_verano"] >= 0.5, "El Niño",
                                np.where(t["oni_verano"] <= -0.5, "La Niña", "Neutral"))
    rho = stats.spearmanr(t["oni_verano"], t["pct_no_apta"])
    nino = t.loc[t["fase_verano"] == "El Niño", "pct_no_apta"]
    nina = t.loc[t["fase_verano"] == "La Niña", "pct_no_apta"]
    neutral = t.loc[t["fase_verano"] == "Neutral", "pct_no_apta"]
    mw = stats.mannwhitneyu(nino, nina, alternative="two-sided")
    t["pct_no_apta"] = t["pct_no_apta"].round(1)
    # Nivel muestra: logit no_apta ~ fase + mes + punto, errores agrupados por mes-año
    e = e.merge(oni_v.rename("oni_verano").reset_index(), on="verano", how="inner")
    e = e[e["verano"] > 2011]
    e["fase_verano"] = pd.Categorical(np.where(e["oni_verano"] >= 0.5, "El Niño",
                                               np.where(e["oni_verano"] <= -0.5, "La Niña", "Neutral")),
                                      categories=["Neutral", "La Niña", "El Niño"])
    e["y"] = e["no_apta"].astype(int)
    # Puntos sin ningún evento (p. ej. Puerto del Buceo, 10 evaluaciones) generan separación
    # perfecta en su dummy y el logit no converge: se excluyen del modelo.
    con_eventos = e.groupby("punto")["y"].transform("sum") > 0
    e = e[con_eventos]
    fit = smf.logit("y ~ C(fase_verano) + C(mes) + C(punto)", data=e).fit(
        disp=False, maxiter=200, cov_type="cluster",
        cov_kwds={"groups": e["periodo"].astype(str).factorize()[0]})
    term = "C(fase_verano)[T.El Niño]"
    ci = fit.conf_int().loc[term]
    summary = {
        "n_veranos": int(len(t)),
        "pct_no_apta_media_por_fase": {"El Niño": round(float(nino.mean()), 1),
                                       "Neutral": round(float(neutral.mean()), 1),
                                       "La Niña": round(float(nina.mean()), 1)},
        "veranos_por_fase": {"El Niño": int(len(nino)), "Neutral": int(len(neutral)), "La Niña": int(len(nina))},
        "spearman_oni_vs_no_apta": round(float(rho[0]), 3), "p_spearman": float(rho.pvalue),
        "mannwhitney_nino_vs_nina_p": float(mw.pvalue),
        "OR_el_nino_vs_neutral": round(float(np.exp(fit.params[term])), 2),
        "OR_el_nino_vs_neutral_ic95": [round(float(np.exp(ci[0])), 2), round(float(np.exp(ci[1])), 2)],
        "OR_el_nino_vs_neutral_p": float(fit.pvalues[term]),
        "n_evaluaciones": int(len(e)),
    }
    return t.reset_index(), summary


def aptitude_by_month(ev: pd.DataFrame) -> pd.Series:
    e = ev[ev["evaluable"]]
    return (e.groupby("mes")["no_apta"].mean() * 100).round(1)


def oni_salinity_bloom_chain(df: pd.DataFrame, oni: pd.DataFrame) -> dict:
    """Cadena a nivel de temporada (nov-abr): ONI -> salinidad -> floraciones."""
    seas = cyano_by_season(df, oni).dropna(subset=["oni_temporada"])
    r_os = stats.spearmanr(seas["oni_temporada"], seas["sal_anom"])
    r_sb = stats.spearmanr(seas["sal_anom"], seas["pct_floracion"])
    r_ob = stats.spearmanr(seas["oni_temporada"], seas["pct_floracion"])
    return {"n_temporadas": int(len(seas)),
            "rho_oni_salinidad": round(float(r_os[0]), 2), "p_oni_salinidad": float(r_os.pvalue),
            "rho_salinidad_floracion": round(float(r_sb[0]), 2),
            "rho_oni_floracion": round(float(r_ob[0]), 2),
            "r2_aprox_oni_explica_salinidad": round(float(r_os[0]) ** 2, 2)}


# ---------------------------------------------------------------- ENSO vs cianobacterias
def cyano_by_phase(df: pd.DataFrame) -> pd.DataFrame:
    d = df[df["mes"].isin(BLOOM_MONTHS) & df["fase"].isin(MAIN_PHASES)]
    t = pd.crosstab(d["fase"], d["cianobacterias"], normalize="index").mul(100).round(2)
    t["n_muestras"] = d.groupby("fase")["floracion"].count()  # solo muestras con dato de cianobacterias
    t["pct_floracion"] = (d.groupby("fase")["floracion"].mean() * 100).round(2)
    return t.reindex(MAIN_PHASES)


def cyano_logit(df: pd.DataFrame) -> dict:
    """Logit floración ~ fase + mes + punto; errores agrupados por mes-año (muestras del
    mismo mes comparten condiciones del río). Restringido a la temporada de floraciones."""
    d = df[df["mes"].isin(BLOOM_MONTHS) & df["fase"].isin(MAIN_PHASES)].dropna(subset=["floracion"]).copy()
    d["fase"] = pd.Categorical(d["fase"], categories=["Neutral", "La Niña", "El Niño"])
    groups = d["periodo"].astype(str).factorize()[0]
    fit = smf.logit("floracion ~ C(fase) + C(mes) + C(punto)", data=d).fit(
        disp=False, maxiter=200, cov_type="cluster", cov_kwds={"groups": groups})
    out = {"n": int(len(d)), "n_clusters_mes": int(len(set(groups)))}
    for term, name in (("C(fase)[T.El Niño]", "OR_el_nino_vs_neutral"),
                       ("C(fase)[T.La Niña]", "OR_la_nina_vs_neutral")):
        ci = fit.conf_int().loc[term]
        out[name] = round(float(np.exp(fit.params[term])), 2)
        out[name + "_ic95"] = [round(float(np.exp(ci[0])), 2), round(float(np.exp(ci[1])), 2)]
        out[name + "_p"] = float(fit.pvalues[term])
    # Cadena ENSO -> salinidad -> floración
    d2 = d.dropna(subset=["salinidad"])
    fit2 = smf.logit("floracion ~ salinidad + C(mes) + C(punto)", data=d2).fit(
        disp=False, maxiter=200, cov_type="cluster",
        cov_kwds={"groups": d2["periodo"].astype(str).factorize()[0]})
    ci = fit2.conf_int().loc["salinidad"]
    out["OR_por_psu_salinidad"] = round(float(np.exp(fit2.params["salinidad"])), 3)
    out["OR_por_psu_salinidad_ic95"] = [round(float(np.exp(ci[0])), 3), round(float(np.exp(ci[1])), 3)]
    out["OR_por_psu_salinidad_p"] = float(fit2.pvalues["salinidad"])
    return out


def cyano_by_season(df: pd.DataFrame, oni: pd.DataFrame) -> pd.DataFrame:
    """Unidad = temporada de verano (nov-abr). Es el nivel con observaciones realmente
    independientes: ~15 temporadas. Temporada 2016 = nov-2015 a abr-2016."""
    d = df[df["mes"].isin(BLOOM_MONTHS)].dropna(subset=["floracion"]).copy()
    d["temporada"] = np.where(d["mes"] >= 11, d["anio"] + 1, d["anio"])
    o = oni.copy()
    o["mes"] = o["periodo"].dt.month
    o["temporada"] = np.where(o["mes"] >= 11, o["periodo"].dt.year + 1, o["periodo"].dt.year)
    o = o[o["mes"].isin(BLOOM_MONTHS)].groupby("temporada")["oni"].mean()
    t = d.groupby("temporada").agg(
        n=("floracion", "size"), pct_floracion=("floracion", "mean"),
        pct_espuma=("cianobacterias", lambda s: (s == "Espuma").mean()),
        sal_media=("salinidad", "mean"), sal_anom=("sal_anom", "mean"))
    t["oni_temporada"] = o
    t["pct_floracion"] *= 100
    t["pct_espuma"] *= 100
    # Sólo temporadas completas (con los 6 meses muestreados)
    meses = d.groupby("temporada")["mes"].nunique()
    t = t[meses == len(BLOOM_MONTHS)].round(3)
    return t.reset_index()
