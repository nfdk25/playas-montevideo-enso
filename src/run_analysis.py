"""Orquestador del análisis. Ejecutar desde la carpeta src/:  python run_analysis.py"""
import json

import numpy as np
import pandas as pd
from scipy import stats

from config import OUT_TABLES, PROCESSED, ENT_OFFICIAL_SINCE
from etl import load_samples, quality_report
from enso import load_oni, attach_oni, episodes_table
from compliance import evaluate_aptitude, aptitude_summary, validate_against_official
import stats_tests as st


def _jsonable(o):
    if isinstance(o, dict):
        return {k: _jsonable(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [_jsonable(v) for v in o]
    if isinstance(o, (np.floating, np.integer)):
        return o.item()
    return o


def main():
    res = {}
    df = load_samples()
    oni = load_oni()
    df = attach_oni(df, oni)
    df.to_csv(PROCESSED / "muestras_con_oni.csv", index=False)

    res["cobertura"] = {"desde": str(df["fecha"].min().date()), "hasta": str(df["fecha"].max().date()),
                        "muestras": int(len(df)), "puntos": int(df["punto"].nunique()),
                        "muestras_sin_oni": int(df["oni"].isna().sum())}
    quality_report(df).to_csv(OUT_TABLES / "00_calidad_datos_por_anio.csv")
    episodes_table(oni).to_csv(OUT_TABLES / "01_episodios_enso.csv", index=False)

    # Verificación de la costa: oeste debería ser menos salino (más influencia fluvial)
    res["salinidad_mediana_por_costa"] = df.groupby("costa")["salinidad"].median().round(1).to_dict()

    # ---------- 1. Aptitud Decreto 226/25
    val = validate_against_official(df)
    res["validacion_mg5"] = {"filas_oficiales": int(len(val)),
                             "pct_coincide_1pct": round(float((val["error_rel"] < 0.01).mean() * 100), 1)}
    val.to_csv(OUT_TABLES / "02_validacion_mg5_vs_oficial.csv", index=False)

    ev = evaluate_aptitude(df)
    ev.to_csv(PROCESSED / "evaluaciones_aptitud.csv", index=False)
    ap_point = aptitude_summary(ev, ["punto", "playa", "costa"]).sort_values("pct_no_apta", ascending=False)
    ap_point.to_csv(OUT_TABLES / "03_aptitud_por_punto.csv")
    ap_year = aptitude_summary(ev, "anio")
    ap_year.to_csv(OUT_TABLES / "04_aptitud_por_anio.csv")
    ap_coast = aptitude_summary(ev, "costa")
    e_ok = ev[ev["evaluable"]]
    res["aptitud"] = {
        "evaluaciones": int(len(e_ok)),
        "pct_no_apta_total": round(float(e_ok["no_apta"].mean() * 100), 1),
        "por_costa": ap_coast["pct_no_apta"].to_dict(),
        "desde_resolucion_1136_26": round(float(e_ok.loc[e_ok["dia"] >= ENT_OFFICIAL_SINCE, "no_apta"].mean() * 100), 1),
        "n_desde_resolucion": int((e_ok["dia"] >= ENT_OFFICIAL_SINCE).sum()),
        "peor_punto": ap_point.index[0][1] + f" ({ap_point.index[0][0]})",
        "peor_punto_pct": float(ap_point["pct_no_apta"].iloc[0]),
        "mejor_punto": ap_point.index[-1][1] + f" ({ap_point.index[-1][0]})",
        "mejor_punto_pct": float(ap_point["pct_no_apta"].iloc[-1]),
    }

    st.aptitude_by_month(ev).to_csv(OUT_TABLES / "04b_aptitud_por_mes.csv")
    res["aptitud_por_mes"] = st.aptitude_by_month(ev).to_dict()
    sv, s_sum = st.summer_aptitude_enso(ev, oni)
    sv.to_csv(OUT_TABLES / "04c_aptitud_verano_por_enso.csv", index=False)
    res["aptitud_verano_enso"] = s_sum

    # ---------- 2. Lluvia vs sin lluvia
    res["lluvia"] = {v: st.rain_effect(df, v) for v in ("enterococos", "coliformes")}
    st.rain_by_point(df, "enterococos").to_csv(OUT_TABLES / "05_lluvia_por_punto_enterococos.csv", index=False)

    # ---------- 3. Coliformes vs enterococos
    res["coliformes_vs_enterococos"] = st.fecal_indicator_agreement(df)

    # ---------- 4. ENSO vs salinidad
    m = st.monthly_salinity(df)
    m.to_csv(OUT_TABLES / "06_salinidad_mensual_oni.csv", index=False)
    res["salinidad_enso"] = st.salinity_by_phase(m)
    lags = st.salinity_oni_lags(df, oni)
    lags.to_csv(OUT_TABLES / "07_salinidad_vs_oni_rezagos.csv", index=False)
    best = lags.loc[lags["pendiente_psu_por_unidad_oni"].idxmin()]
    res["salinidad_oni_mejor_rezago"] = _jsonable(best.to_dict())

    # ---------- 5. ENSO vs cianobacterias
    cp = st.cyano_by_phase(df)
    cp.to_csv(OUT_TABLES / "08_cianobacterias_por_fase.csv")
    res["cianobacterias_por_fase"] = _jsonable(cp[["n_muestras", "pct_floracion"]].to_dict(orient="index"))
    res["cianobacterias_logit"] = st.cyano_logit(df)
    seas = st.cyano_by_season(df, oni)
    seas.to_csv(OUT_TABLES / "09_cianobacterias_por_temporada.csv", index=False)
    s = seas.dropna(subset=["oni_temporada"])
    r1 = stats.spearmanr(s["oni_temporada"], s["pct_floracion"])
    r2 = stats.spearmanr(s["sal_anom"], s["pct_floracion"])
    res["cianobacterias_temporadas"] = {
        "n_temporadas": int(len(s)),
        "spearman_oni_vs_floracion": round(float(r1[0]), 3), "p_oni": float(r1.pvalue),
        "spearman_salanom_vs_floracion": round(float(r2[0]), 3), "p_sal": float(r2.pvalue)}

    res["cadena_oni_salinidad_floracion"] = st.oni_salinity_bloom_chain(df, oni)
    res["fase_enso_2026"] = oni.loc[oni["periodo"] >= "2026-01", ["periodo", "oni", "fase"]].astype(str).to_dict("records")

    res = _jsonable(res)
    with open(OUT_TABLES.parent / "resultados.json", "w", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False, indent=2, default=str)
    print(json.dumps(res, ensure_ascii=False, indent=2, default=str))


if __name__ == "__main__":
    main()
