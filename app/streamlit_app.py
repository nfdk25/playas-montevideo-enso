"""Demo interactiva para grabar en 30-45 s.
Ejecutar desde la raíz del repo:  streamlit run app/streamlit_app.py
"""
import sys
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from etl import load_samples  # noqa: E402
from enso import load_oni, attach_oni  # noqa: E402
from compliance import evaluate_aptitude  # noqa: E402

st.set_page_config(page_title="Playas de Montevideo · Calidad de agua", layout="wide")
PHASE_COLOR = {"La Niña": "#257de0", "Neutral": "#9a9a9a", "El Niño": "#f47230",
               "El Niño (provisional)": "#f9a77d"}


@st.cache_data
def get_data():
    oni = load_oni()
    df = attach_oni(load_samples(), oni)
    ev = evaluate_aptitude(df)
    return df, ev, oni


df, ev, oni = get_data()

st.title("Calidad de agua en playas de Montevideo, 2011–2026")
st.caption("Datos abiertos de la Intendencia de Montevideo + índice ONI (NOAA CPC). "
           "Regla de aptitud del Decreto 226/25 aplicada retroactivamente (ejercicio analítico).")

playas = sorted(df["playa"].unique())
playa = st.sidebar.selectbox("Playa", playas, index=playas.index("Santa Catalina"))
anios = st.sidebar.slider("Años", 2011, 2026, (2011, 2026))

d = df[(df["playa"] == playa) & df["anio"].between(*anios)]
e = ev[(ev["playa"] == playa) & ev["anio"].between(*anios) & ev["evaluable"]]

c1, c2, c3, c4 = st.columns(4)
c1.metric("Muestras", f"{len(d):,}".replace(",", "."))
c2.metric("% evaluaciones no aptas", f"{e['no_apta'].mean() * 100:.1f}%" if len(e) else "s/d")
dry = d.loc[~d["lluvia"], "enterococos"].dropna()
wet = d.loc[d["lluvia"], "enterococos"].dropna()
if len(dry) and len(wet):
    from scipy.stats import gmean
    c3.metric("Enterococos: lluvia vs seco", f"x{gmean(wet[wet > 0]) / gmean(dry[dry > 0]):.1f}")
else:
    c3.metric("Enterococos: lluvia vs seco", "s/d")
c4.metric("% floraciones (nov–abr)",
          f"{d[d['mes'].isin([11, 12, 1, 2, 3, 4])]['floracion'].mean() * 100:.1f}%")

st.subheader("Enterococos en el tiempo")
fig = px.scatter(d.dropna(subset=["enterococos"]), x="fecha", y="enterococos", color="tipo",
                 log_y=True, opacity=0.6,
                 color_discrete_map={"Representativo": "#9a9a9a", "No Representativo": "#257de0"},
                 labels={"enterococos": "UFC/100 ml", "fecha": "", "tipo": ""})
if len(e):
    fig.add_trace(go.Scatter(x=e["fecha"], y=e["mg5"], mode="lines", name="Media geométrica móvil (5)",
                             line=dict(color="#191919", width=2)))
fig.add_hline(y=200, line_dash="dash", line_color="#666", annotation_text="200 (media geométrica)")
fig.add_hline(y=500, line_dash="dot", line_color="#666", annotation_text="500 (muestra puntual)")
fig.update_layout(height=380, legend=dict(orientation="h", y=1.1), margin=dict(t=30, b=10))
st.plotly_chart(fig, width="stretch")

left, right = st.columns(2)
with left:
    st.subheader("Salinidad según fase ENSO")
    s = d.dropna(subset=["sal_anom", "fase"])
    fig2 = px.box(s, x="fase", y="sal_anom", color="fase", color_discrete_map=PHASE_COLOR,
                  category_orders={"fase": ["La Niña", "Neutral", "El Niño", "El Niño (provisional)"]},
                  labels={"sal_anom": "Anomalía de salinidad (PSU)", "fase": ""}, points=False)
    fig2.update_layout(showlegend=False, height=340, margin=dict(t=10))
    st.plotly_chart(fig2, width="stretch")
with right:
    st.subheader("Cianobacterias (nov–abr) por fase")
    b = d[d["mes"].isin([11, 12, 1, 2, 3, 4])].dropna(subset=["fase", "floracion"])
    t = b.groupby("fase")["floracion"].mean().mul(100).reindex(["La Niña", "Neutral", "El Niño"]).reset_index()
    fig3 = px.bar(t, x="fase", y="floracion", color="fase", color_discrete_map=PHASE_COLOR, text_auto=".1f",
                  labels={"floracion": "% muestras con floración", "fase": ""})
    fig3.update_layout(showlegend=False, height=340, margin=dict(t=10))
    st.plotly_chart(fig3, width="stretch")

st.caption("Los enterococos aún no tienen todas las verificaciones requeridas para uso regulatorio (nota de la IM). "
           "Análisis: Néstor F. Domínguez.")
