"""Gráficos para LinkedIn: 300 DPI, formato 4:5 (1800x2250 px), anotaciones directas.
Ejecutar después de run_analysis.py:  python viz.py
"""
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
import numpy as np
import pandas as pd

from config import OUT_TABLES, OUT_FIGS, PROCESSED, ENT_MG5_LIMIT

# ------------------------------------------------------------------ estilo
for f in font_manager.findSystemFonts():
    if "Inter" in f:
        font_manager.fontManager.addfont(f)
FONT = "Inter" if any("Inter" in f.name for f in font_manager.fontManager.ttflist) else "DejaVu Sans"

INK, INK2, GRID = "#191919", "#666666", "#e6e6e6"
BLUE, ORANGE, AQUA, VIOLET, GRAY = "#257de0", "#f47230", "#00b894", "#6a4ce2", "#9a9a9a"
PHASE_COLOR = {"La Niña": BLUE, "Neutral": GRAY, "El Niño": ORANGE}
COAST_COLOR = {"Oeste": AQUA, "Este": VIOLET}
SOURCE = "Fuente: Intendencia de Montevideo (catálogo de datos abiertos) · ONI: NOAA CPC · Análisis: Néstor Fabian Domínguez"

plt.rcParams.update({
    "font.family": FONT, "font.size": 11, "text.color": INK,
    "axes.edgecolor": GRID, "axes.labelcolor": INK2, "axes.titlesize": 12,
    "axes.spines.top": False, "axes.spines.right": False,
    "xtick.color": INK2, "ytick.color": INK2,
    "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.8,
    "savefig.dpi": 300, "figure.dpi": 100, "axes.axisbelow": True,
})
FIGSIZE = (6, 7.5)  # 4:5 -> 1800 x 2250 px a 300 DPI


# CHART_ONLY=1 -> exporta solo el gráfico (sin título, subtítulo, notas ni fuente), recortado,
# para editar esos textos en otra herramienta (p. ej. el carrusel editable).
import os
CHART_ONLY = os.environ.get("CHART_ONLY") == "1"


def note(fig, text):
    if not CHART_ONLY:
        fig.text(0.06, 0.045, text, fontsize=7.8, color=INK2, linespacing=1.4)


def headline(fig, title, subtitle, sub_y=0.895):
    if CHART_ONLY:
        return
    fig.text(0.06, 0.965, title, fontsize=17, fontweight="bold", va="top", ha="left", wrap=True)
    fig.text(0.06, sub_y, subtitle, fontsize=10.5, color=INK2, va="top", ha="left", linespacing=1.4)
    fig.text(0.06, 0.018, SOURCE, fontsize=6.8, color=INK2, ha="left")


def save(fig, name):
    if CHART_ONLY:
        out = OUT_FIGS / "solo_grafico"
        out.mkdir(exist_ok=True)
        path = out / f"{name}.png"
        fig.savefig(path, dpi=300, facecolor="white", bbox_inches="tight", pad_inches=0.12)
    else:
        path = OUT_FIGS / f"{name}.png"
        fig.savefig(path, dpi=300, facecolor="white")
    plt.close(fig)
    print("ok", path.name)


def load_results():
    with open(OUT_TABLES.parent / "resultados.json", encoding="utf-8") as f:
        return json.load(f)


def fmt(x, d=1):
    return f"{x:,.{d}f}".replace(",", "X").replace(".", ",").replace("X", ".")


# ------------------------------------------------------------------ 1. aptitud por playa
def fig_aptitud(res, min_eval=200):
    t = pd.read_csv(OUT_TABLES / "03_aptitud_por_punto.csv")
    t = t[t["evaluaciones"] >= min_eval].copy()
    # Pocitos tiene 2 puntos; se etiqueta el punto de muestreo para no duplicar nombres
    t["label"] = t["playa"].where(t["punto"] != "POC", "Pocitos (Barreiro)")
    t = t.sort_values("pct_no_apta")
    fig = plt.figure(figsize=FIGSIZE)
    ax = fig.add_axes([0.33, 0.16, 0.6, 0.64])
    ax.barh(t["label"], t["pct_no_apta"], color=t["costa"].map(COAST_COLOR), height=0.72)
    for y, v in enumerate(t["pct_no_apta"]):
        ax.text(v + 0.8, y, f"{fmt(v)}%", va="center", fontsize=8.5, color=INK)
    avg = res["aptitud"]["pct_no_apta_total"]
    ax.axvline(avg, color=INK2, lw=1, ls=(0, (3, 3)))
    ax.text(avg + 0.8, len(t) - 0.4, f"Promedio {fmt(avg)}%", fontsize=8.5, color=INK2, va="bottom")
    ax.set_xlim(0, 70)
    ax.set_xlabel("% de evaluaciones no aptas")
    ax.grid(axis="y", visible=False)
    ax.tick_params(axis="y", length=0, labelsize=9.5)
    for i, (c, col) in enumerate(COAST_COLOR.items()):
        ax.text(52, 2.2 - i * 1.1, f"■ Costa {c.lower()}", color=col, fontsize=9.5, fontweight="bold")
    headline(fig, "Santa Catalina falla 6 de cada 10\nevaluaciones de aptitud",
             f"Regla: Decreto 226/25 aplicada retroactivamente.\nPuntos con ≥ {min_eval} evaluaciones, 2011–2026.", sub_y=0.875)
    note(fig, "No apta: media geométrica móvil de 5 muestras > 200 UFC/100 ml o una muestra > 500.\n"
             "Ejercicio analítico, no dictamen oficial.")
    save(fig, "fig1_aptitud_por_playa")


# ------------------------------------------------------------------ 2. lluvia
def fig_lluvia(res):
    t = pd.read_csv(OUT_TABLES / "05_lluvia_por_punto_enterococos.csv")
    ap = pd.read_csv(OUT_TABLES / "03_aptitud_por_punto.csv")
    keep = ap.loc[ap["evaluaciones"] >= 200, "punto"]
    t = t[t["punto"].isin(keep)].copy()
    t["label"] = t["playa"].where(t["punto"] != "POC", "Pocitos (Barreiro)")
    t = t.sort_values("mg_con_lluvia")
    fig = plt.figure(figsize=FIGSIZE)
    ax = fig.add_axes([0.33, 0.1, 0.6, 0.68])
    y = np.arange(len(t))
    ax.hlines(y, t["mg_sin_lluvia"], t["mg_con_lluvia"], color=GRID, lw=3, zorder=1)
    ax.scatter(t["mg_sin_lluvia"], y, s=46, color=GRAY, zorder=2, edgecolor="white", linewidth=1.5)
    ax.scatter(t["mg_con_lluvia"], y, s=46, color=BLUE, zorder=3, edgecolor="white", linewidth=1.5)
    ax.set_xscale("log")
    ax.set_yticks(y, t["label"])
    ax.axvline(ENT_MG5_LIMIT, color=INK2, lw=1, ls=(0, (3, 3)))
    ax.text(ENT_MG5_LIMIT * 1.05, len(t) - 0.5, "Referencia: 200", fontsize=8.5, color=INK2)
    top = t.iloc[-1]
    ax.text(top["mg_sin_lluvia"] / 1.12, len(t) - 1, "Sin lluvia", ha="right", bbox=dict(fc="white", ec="none", pad=1), va="center", fontsize=9, color=INK2)
    ax.text(top["mg_con_lluvia"] * 1.12, len(t) - 1, "Con lluvia", ha="left", va="center", fontsize=9,
            color=INK, fontweight="bold")
    ax.set_xlim(8, 4000)
    ax.set_xticks([10, 30, 100, 300, 1000, 3000], ["10", "30", "100", "300", "1.000", "3.000"])
    ax.set_xlabel("Enterococos, media geométrica (UFC/100 ml, escala log)")
    ax.grid(axis="y", visible=False)
    ax.tick_params(axis="y", length=0, labelsize=9.5)
    r = res["lluvia"]["enterococos"]
    lo, hi = r["ratio_ajustado_ic95"]
    headline(fig, f"Después de la lluvia, los enterococos\nse multiplican por {fmt(r['ratio_ajustado'])}",
             f"Ajustado por playa, mes y año (IC 95%: {fmt(lo, 2)}–{fmt(hi, 2)}). Muestras > 500 UFC:\n"
             f"{fmt(r['pct_sobre_500_sin'])}% sin lluvia vs {fmt(r['pct_sobre_500_con'])}% con lluvia. "
             f"n = {fmt(r['n_sin_lluvia'] + r['n_con_lluvia'], 0)} muestras, 2012–2026.")
    save(fig, "fig2_lluvia_enterococos")


# ------------------------------------------------------------------ 3. aptitud en verano según ENSO
def fig_verano_enso(res):
    t = pd.read_csv(OUT_TABLES / "04c_aptitud_verano_por_enso.csv")
    s = res["aptitud_verano_enso"]
    mes = res["aptitud_por_mes"]
    fig = plt.figure(figsize=FIGSIZE)
    ax = fig.add_axes([0.12, 0.17, 0.83, 0.56])
    x = np.arange(len(t))
    ax.bar(x, t["pct_no_apta"], color=[PHASE_COLOR[f] for f in t["fase_verano"]], width=0.72)
    for i, v in enumerate(t["pct_no_apta"]):
        ax.text(i, v + 0.5, fmt(v), ha="center", fontsize=7.5, color=INK)
    # Verano 2026-27: en curso, sin datos todavía
    xn = len(t)
    ax.bar(xn, 26, width=0.72, color="none", edgecolor=ORANGE, linewidth=1.5, linestyle=(0, (3, 2)))
    ax.text(xn, 13, "?", ha="center", va="center", fontsize=20, fontweight="bold", color=ORANGE)
    ax.text(xn - 0.2, 27, "2026-27:\nEl Niño muy\nfuerte en curso", ha="right", va="bottom", fontsize=8,
            color=INK, linespacing=1.2)
    labels = [f"{v - 1}-{str(v)[2:]}" for v in t["verano"]] + ["26-27"]
    labels = [l if l == "26-27" else l[2:] for l in labels]
    ax.set_xticks(np.arange(len(labels)), labels, rotation=90, fontsize=8.5)
    ax.tick_params(axis="x", length=0)
    ax.set_ylim(0, 33)
    ax.set_ylabel("% evaluaciones 'no apta' en dic–mar")
    ax.grid(axis="x", visible=False)
    for i, p in enumerate(["El Niño", "Neutral", "La Niña"]):
        ax.text(0.02, 0.97 - i * 0.065, f"■ {p}: {fmt(s['pct_no_apta_media_por_fase'][p])}% "
                f"({s['veranos_por_fase'][p]} veranos)", transform=ax.transAxes, fontsize=9.5,
                color=PHASE_COLOR[p] if p != "Neutral" else INK2, fontweight="bold", va="top")
    lo, hi = s["OR_el_nino_vs_neutral_ic95"]
    headline(fig, "En los veranos con El Niño, el doble\nde evaluaciones 'no apta'",
             f"Temporada de playa (dic–mar). Fase ENSO según el ONI medio del verano.\n"
             f"Ajustando por mes y playa, El Niño multiplica las chances de 'no apta' por {fmt(s['OR_el_nino_vs_neutral'], 1)}\n"
             f"(IC 95%: {fmt(lo, 1)}–{fmt(hi, 1)}) frente a un verano neutral.")
    note(fig, f"Contexto: en invierno es peor (julio: {fmt(mes['7'])}% no apta) que en verano (enero: {fmt(mes['1'])}%).\n"
             "Solo 15 veranos: evidencia a confirmar. Ejercicio analítico, no dictamen oficial.")
    save(fig, "fig3_aptitud_verano_enso")


# ------------------------------------------------------------------ 4. ONI vs salinidad
def fig_enso_salinidad(res):
    s = res["salinidad_enso"]["por_fase"]
    b = res["salinidad_oni_mejor_rezago"]
    order = ["La Niña", "Neutral", "El Niño"]
    vals = [s[p]["anom_media_psu"] for p in order]
    los = [s[p]["ic95"][0] for p in order]
    his = [s[p]["ic95"][1] for p in order]
    fig = plt.figure(figsize=FIGSIZE)
    ax = fig.add_axes([0.14, 0.18, 0.8, 0.53])
    x = np.arange(3)
    ax.bar(x, vals, color=[PHASE_COLOR[p] for p in order], width=0.6)
    ax.errorbar(x, vals, yerr=[np.array(vals) - np.array(los), np.array(his) - np.array(vals)],
                fmt="none", ecolor=INK2, elinewidth=1.2, capsize=6)
    ax.axhline(0, color=INK, lw=1)
    notes = ["más agua salada", "", "más agua dulce"]
    for i, v in enumerate(vals):
        sign = "+" if v > 0 else "−"
        label = f"{sign}{fmt(abs(v), 1)} PSU"
        if v >= 0:
            ax.text(i, his[i] + 0.25, label, ha="center", va="bottom", fontsize=13, fontweight="bold")
            if notes[i]:
                ax.text(i, his[i] + 0.85, notes[i], ha="center", va="bottom", fontsize=9.5, color=INK2)
        else:
            ax.text(i, los[i] - 0.25, label, ha="center", va="top", fontsize=13, fontweight="bold")
            ax.text(i, los[i] - 0.85, notes[i], ha="center", va="top", fontsize=9.5, color=INK2)
    ax.set_xticks(x, [f"{p}\n({s[p]['meses']} meses)" for p in order], fontsize=10.5)
    ax.tick_params(axis="x", length=0, pad=8)
    ax.set_ylim(-5, 5.5)
    ax.set_ylabel("Salinidad vs lo normal para ese mes y playa (PSU)")
    ax.grid(axis="x", visible=False)
    headline(fig, "En años de El Niño, la costa de\nMontevideo tiene menos sal",
             "El Niño trae más lluvia a la cuenca del Plata: el río aporta más agua dulce.\n"
             f"La salinidad reacciona con unos {int(b['lag_meses'])} meses de rezago respecto al ONI.\n"
             "Barras: anomalía media mensual, 2011–2026 (IC 95% bootstrap).")
    note(fig, "Anomalía = salinidad medida menos el promedio histórico de esa playa en ese mes calendario\n"
             "(así se descuenta la estacionalidad).")
    save(fig, "fig4_enso_salinidad")


# ------------------------------------------------------------------ 5. cianobacterias por fase
def fig_ciano_fase(res):
    t = pd.read_csv(OUT_TABLES / "08_cianobacterias_por_fase.csv")
    fig = plt.figure(figsize=FIGSIZE)
    ax = fig.add_axes([0.13, 0.12, 0.82, 0.6])
    x = np.arange(len(t))
    ax.bar(x, t["pct_floracion"], color=[PHASE_COLOR[f] for f in t["fase"]], width=0.62)
    for i, r in t.iterrows():
        ax.text(i, r["pct_floracion"] + 0.5, f"{fmt(r['pct_floracion'])}%", ha="center", fontsize=13, fontweight="bold")
    ax.set_xticks(x, [f"{f}\nn = {fmt(n, 0)} muestras" for f, n in zip(t["fase"], t["n_muestras"])], fontsize=10.5)
    ax.tick_params(axis="x", length=0, pad=6)
    ax.set_ylim(0, 22)
    ax.set_ylabel("% de muestras con floración (Presencia o Espuma)")
    ax.grid(axis="x", visible=False)
    lg = res["cianobacterias_logit"]
    headline(fig, "En años de El Niño, las floraciones\nde cianobacterias se ven casi 4 veces más\nque en La Niña",
             "Temporada nov–abr, 2011–2026. Logit ajustado por mes y playa:\n"
             f"El Niño OR = {fmt(lg['OR_el_nino_vs_neutral'], 2)} (IC {fmt(lg['OR_el_nino_vs_neutral_ic95'][0], 2)}–{fmt(lg['OR_el_nino_vs_neutral_ic95'][1], 2)})\n"
             f"La Niña OR = {fmt(lg['OR_la_nina_vs_neutral'], 2)} (IC {fmt(lg['OR_la_nina_vs_neutral_ic95'][0], 2)}–{fmt(lg['OR_la_nina_vs_neutral_ic95'][1], 2)}) vs neutral.")
    if not CHART_ONLY:
        fig.texts[1].set_position((0.06, 0.85))
    save(fig, "fig5_cianobacterias_por_fase")


# ------------------------------------------------------------------ 6. temporadas: salinidad vs floración
def fig_ciano_temporadas(res):
    t = pd.read_csv(OUT_TABLES / "09_cianobacterias_por_temporada.csv").dropna(subset=["oni_temporada"])
    ph = np.where(t["oni_temporada"] >= 0.5, "El Niño", np.where(t["oni_temporada"] <= -0.5, "La Niña", "Neutral"))
    fig = plt.figure(figsize=FIGSIZE)
    ax = fig.add_axes([0.13, 0.1, 0.8, 0.66])
    for p in ["La Niña", "Neutral", "El Niño"]:
        s = t[ph == p]
        ax.scatter(s["sal_anom"], s["pct_floracion"], s=90, color=PHASE_COLOR[p], edgecolor="white",
                   linewidth=2, zorder=3, label=p)
    for _, r in t.iterrows():
        lab = f"{int(r['temporada']) - 1}-{str(int(r['temporada']))[2:]}"
        ax.annotate(lab, (r["sal_anom"], r["pct_floracion"]), xytext=(6, 4), textcoords="offset points",
                    fontsize=8, color=INK2)
    z = np.polyfit(t["sal_anom"], t["pct_floracion"], 1)
    xs = np.linspace(t["sal_anom"].min(), t["sal_anom"].max(), 50)
    ax.plot(xs, np.polyval(z, xs), color=INK2, lw=1, ls=(0, (3, 3)), zorder=1)
    ax.set_xlabel("Anomalía de salinidad en la temporada (PSU)")
    ax.set_ylabel("% de muestras con floración")
    ax.legend(frameon=False, loc="upper right", fontsize=9.5, title="Fase ENSO (ONI nov–abr)", title_fontsize=8.5)
    c = res["cianobacterias_temporadas"]
    headline(fig, "El mediador es el agua dulce,\nno El Niño en sí",
             f"{c['n_temporadas']} veranos completos. Floración vs salinidad: ρ = {fmt(c['spearman_salanom_vs_floracion'], 2)};\n"
             f"vs ONI: ρ = {fmt(c['spearman_oni_vs_floracion'], 2)}. El Niño 2023-24 casi no bajó la salinidad\n"
             "y tuvo pocas floraciones. Pocas temporadas: evidencia exploratoria.")
    save(fig, "fig6_cianobacterias_temporadas")


# ------------------------------------------------------------------ 8. ONI ago-oct 1950-2026 (récord)
def fig_oni_record():
    a = pd.read_csv(PROCESSED.parent / "external" / "oni_aso_1950_2026.txt", sep=r"\s+")
    fig = plt.figure(figsize=FIGSIZE)
    ax = fig.add_axes([0.11, 0.17, 0.85, 0.56])
    col = np.where(a["YR"] == 2026, ORANGE, np.where(a["YR"].isin([1997, 2015]), "#7a7a7a", "#cfcfcf"))
    ax.bar(a["YR"], a["ANOM"], width=0.8, color=col)
    ax.axhline(0, color=INK2, lw=0.8)
    for yr, ha in ((1997, "center"), (2015, "center")):
        v = float(a.loc[a["YR"] == yr, "ANOM"].iloc[0])
        ax.text(yr, v + 0.08, f"{yr}\n{fmt(v, 2)}", ha=ha, va="bottom", fontsize=9, color=INK2, linespacing=1.2)
    v26 = float(a.loc[a["YR"] == 2026, "ANOM"].iloc[0])
    ax.text(2026, v26 + 0.08, f"2026\n{fmt(v26, 2)}", ha="center", va="bottom", fontsize=11, fontweight="bold",
            color=ORANGE, linespacing=1.2)
    ax.set_ylim(-1.7, 3.0)
    ax.set_xlim(1948, 2029)
    ax.set_ylabel("ONI ago–oct (°C sobre lo normal)")
    ax.grid(axis="x", visible=False)
    headline(fig, "El Pacífico, más caliente que en\ncualquier agosto–octubre desde 1950",
             f"Índice ONI de NOAA, trimestre ago–oct, 1950–2026. Este año ({fmt(v26, 2)})\n"
             "supera a los dos Niños más fuertes de la historia moderna:\n1997 (2,04) y 2015 (2,02).", sub_y=0.865)
    note(fig, "Récord para esta época del año, no necesariamente del evento: los Niños suelen alcanzar su pico\n"
         "entre noviembre y enero. NOAA usa ahora el RONI como medida principal; acá se muestra el ONI tradicional.")
    save(fig, "fig8_oni_ago_oct_1950_2026")


# ------------------------------------------------------------------ 9. salinidad de noviembre por año
def fig_salinidad_noviembre():
    m = pd.read_csv(OUT_TABLES / "06_salinidad_mensual_oni.csv")
    m = m[m["periodo"].str.endswith("-11")].copy()
    m["anio"] = m["periodo"].str[:4].astype(int)
    fig = plt.figure(figsize=FIGSIZE)
    ax = fig.add_axes([0.13, 0.17, 0.83, 0.56])
    col = np.where(m["anio"] == 2026, ORANGE, np.where(m["sal_anom"] < 0, "#9cc3ef", "#cfcfcf"))
    ax.bar(m["anio"], m["sal_anom"], width=0.72, color=col)
    ax.axhline(0, color=INK2, lw=0.8)
    for _, r in m.iterrows():
        v = r["sal_anom"]
        ax.text(r["anio"], v + (0.3 if v >= 0 else -0.3), fmt(v, 1), ha="center", va="bottom" if v >= 0 else "top",
                fontsize=8 if r["anio"] != 2026 else 10, fontweight="bold" if r["anio"] == 2026 else "normal",
                color=ORANGE if r["anio"] == 2026 else INK2)
    ax.set_xticks(m["anio"], [str(y)[2:] if y != 2026 else "2026" for y in m["anio"]], fontsize=9)
    ax.tick_params(axis="x", length=0)
    ax.set_ylim(-8, 15)
    ax.set_ylabel("Salinidad de noviembre vs lo normal (PSU)")
    ax.grid(axis="x", visible=False)
    ax.text(2013.4, 11.5, "Menos sal = más agua dulce\ndel Río de la Plata", fontsize=8.5, color=INK2, ha="left")
    v = float(m.loc[m["anio"] == 2026, "sal_anom"].iloc[0])
    headline(fig, "Noviembre de 2026: la costa de\nMontevideo, la menos salada en 16 años",
             f"Salinidad media de las playas cada noviembre, frente a lo normal.\n"
             f"Este año: {fmt(v, 1)} PSU. Los más cercanos, 2014 y 2023,\ntambién fueron años de El Niño.", sub_y=0.865)
    note(fig, "Anomalía = salinidad medida menos el promedio de esa playa en ese mes. Nov-2026 con datos hasta el 23/11.\n"
         "La serie de la Intendencia empieza en 2011: no permite comparar con años anteriores.")
    save(fig, "fig9_salinidad_noviembre")


if __name__ == "__main__":
    res = load_results()
    fig_aptitud(res)
    fig_lluvia(res)
    fig_verano_enso(res)
    fig_enso_salinidad(res)
    fig_ciano_fase(res)
    fig_ciano_temporadas(res)
    fig_oni_record()
    fig_salinidad_noviembre()
