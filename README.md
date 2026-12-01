# Playas de Montevideo: lluvia, El Niño y calidad del agua (2011–2026)

**27.545 muestras · 22 puntos de muestreo · 16 años · datos abiertos de la Intendencia de Montevideo cruzados con el índice ONI de NOAA**

> ¿Cuándo una playa deja de ser apta para baños, y qué parte de eso se puede anticipar?
> Este proyecto mide el efecto de la lluvia sobre la contaminación fecal y muestra cómo El Niño, a través del agua dulce del Río de la Plata, cambia la salinidad de la costa y la frecuencia de las floraciones de cianobacterias.

![Salinidad vs ONI](outputs/figures/fig4_enso_salinidad.png)

---

## Hallazgos clave

| # | Pregunta | Resultado |
|---|---|---|
| 1 | ¿Qué tan seguido una playa sería "no apta" con la norma actual? | Con la regla del **Decreto 226/25** aplicada a 15.404 evaluaciones (2011–2026), el **22,5%** sale "no apta". **Santa Catalina: 60,4%**. Del Cerro: 33,2%. Punta Espinillo y Los Cilindros: ~2%. |
| 2 | ¿Cuánto empeora el agua después de llover? | Los enterococos se multiplican **x3,44** (IC 95%: 3,00–3,95), ajustando por playa, mes y año. Las muestras > 500 UFC/100 ml pasan del **9,9% al 30,8%**. |
| 3 | ¿El Niño empeora la temporada de playa? | En dic–mar, los veranos con El Niño promedian **16,5%** de evaluaciones "no apta", contra 8,1% en los neutrales y 6,9% en los de La Niña. Logit ajustado por mes y playa: **OR = 2,89** (IC 1,62–5,16). Son solo 15 veranos, así que es evidencia a confirmar. Como contexto, el invierno es peor que el verano (julio 53%, enero 8%). |
| 4 | ¿El Niño cambia la salinidad de la costa? | Sí. Anomalía media **−2,15 PSU en El Niño vs +3,14 PSU en La Niña** (Kruskal-Wallis p < 0,001). El mejor ajuste es con **2 meses de rezago**: −2,78 PSU por cada +1 °C de ONI (errores HAC). |
| 5 | ¿Y las cianobacterias? | En verano (nov–abr) hay floración en el **17,8%** de las muestras en El Niño, frente al **4,6%** en La Niña. Logit ajustado: OR El Niño = 1,90 (IC 1,10–3,27) y OR La Niña = 0,40 (IC 0,21–0,77), ambos contra neutral. |
| 6 | ¿Por qué el ONI predice peor las floraciones que la salinidad? | Porque es una cadena: ONI → agua dulce → floraciones. Entre veranos, el ONI y la salinidad van muy juntos (ρ = −0,84), y la salinidad con las floraciones también (ρ = −0,78). Pero el ONI está un eslabón más lejos y acumula el ruido de los dos tramos (ρ = 0,57). El ONI anticipa la salinidad (y la aptitud), pero no las floraciones: para eso sirve la salinidad del propio verano. |

**Señal para el verano 2026-27:** NOAA emitió una advertencia de El Niño en junio de 2026, y el ONI llegó a +2,46 en ago–oct (el episodio ya cumple el criterio de 5 trimestres). En oct-2026 la salinidad quedó **6,9 PSU por debajo de lo normal**, un nivel comparable al de 2015-16 y 2018-19, las dos temporadas con más floraciones de la serie. No es un pronóstico: es una condición que conviene monitorear.

---

## Métricas de impacto

- **Para quien gestiona playas:** se cuantifica la recomendación de no bañarse 24 h después de llover: el riesgo de superar 500 UFC/100 ml se triplica.
- **Para la alerta temprana:** el ONI se publica con antelación y anticipa la salinidad con ~2 meses de ventaja. Es una variable barata para priorizar el monitoreo de cianobacterias.
- **Para la priorización de inversión:** dos puntos de la costa oeste (Santa Catalina y Del Cerro) concentran los peores registros de aptitud.

---

## Datos

| Fuente | Descripción | Archivo |
|---|---|---|
| [Intendencia de Montevideo, Catálogo de Datos Abiertos](https://catalogodatos.gub.uy/dataset/intendencia-montevideo-monitoreo-de-agua-de-playas) | Muestras individuales: enterococos, coliformes, salinidad, cianobacterias, turbidez, pH, temperatura y tipo (con o sin lluvia) | `data/raw/datos_de_calidad_de_agua_en_playas.csv` |
| Ídem | Media geométrica oficial de 5 muestras (enterococos y coliformes) | `data/raw/media_geometrica_*.csv` |
| [NOAA CPC, Oceanic Niño Index](https://www.cpc.ncep.noaa.gov/data/indices/oni.ascii.txt) | ONI por trimestre móvil (hasta ASO 2026) | `data/external/oni_noaa_cpc.txt` |

Licencia de los datos de la IM: Licencia de Datos Abiertos de Uruguay (AGESIC).

---

## Metodología

1. **ETL** (`src/etl.py`): tipado y orden por punto. Se calcula la anomalía de salinidad (desvío de cada muestra respecto a su climatología punto × mes calendario), para separar el efecto ENSO de la estacionalidad.
2. **ENSO** (`src/enso.py`): el trimestre móvil del ONI se asigna a su mes central. Un episodio requiere |ONI| ≥ 0,5 durante ≥ 5 trimestres consecutivos (definición operativa de NOAA CPC). El Niño 2026 cumple el criterio con 5 trimestres (AMJ–ASO 2026). Las muestras de oct–nov 2026 todavía no tienen ONI publicado y quedan fuera de los análisis por fase.
3. **Aptitud** (`src/compliance.py`): media geométrica móvil de las últimas 5 muestras **representativas**, con un tramo de hasta 40 días, más la regla de la muestra puntual > 500.
   **Validación:** el cálculo replica la media geométrica oficial publicada por la IM en **98,6%** de las 424 filas (error < 1%).
4. **Estadística** (`src/stats_tests.py`):
   - Lluvia: Mann-Whitney y OLS `log10(enterococos) ~ lluvia + punto + mes + año`, con errores agrupados por **día de muestreo**, porque todos los puntos de un mismo día comparten la lluvia.
   - Salinidad vs ENSO: Kruskal-Wallis sobre anomalías mensuales y regresión con rezagos 0–6 meses, con errores **Newey-West (HAC)** por la autocorrelación.
   - Cianobacterias: logit `floración ~ fase + mes + punto` con errores agrupados por mes-año. Hay además un análisis a nivel de temporada (n = 14 veranos), que es la unidad realmente independiente.

## Limitaciones (leer antes de citar)

- La IM aclara que los **enterococos** aún no tienen todas las verificaciones de una técnica estandarizada para fines de contralor. Sirven para tendencias y correlaciones.
- La regla del **Decreto 226/25** se aplica de forma retroactiva como ejercicio analítico. **No** reproduce los dictámenes oficiales de aptitud.
- En **2011** no hay ninguna muestra "No Representativo". Se asume que la variable no se registraba y ese año se excluye de la comparación con lluvia.
- **ENSO**: según la regla, el período incluye 5 episodios de El Niño (contando el de 2026) y 5 de La Niña (dos de ellos consecutivos en 2020-23). Con 14 veranos, la relación ENSO–floraciones es **exploratoria y asociativa, no causal**.
- La asignación de costa (oeste/este) es geográfica. Se verificó con los datos: la salinidad mediana es 5,0 PSU en el oeste y 11,9 PSU en el este.
- Puntos con pocas evaluaciones válidas (Pocitos-Av. Brasil, Nacional, Zabala, Mulata, Puerto del Buceo) no se incluyen en los rankings de los gráficos.

---

## Estructura del repo

```
playas-montevideo-enso/
├── data/
│   ├── raw/                 # CSV originales de la IM
│   ├── external/            # ONI (NOAA CPC)
│   └── processed/           # generado por el pipeline
├── src/
│   ├── config.py            # rutas, umbrales normativos, parámetros
│   ├── etl.py               # carga y features
│   ├── enso.py              # ONI y clasificación de episodios
│   ├── compliance.py        # aptitud Decreto 226/25 + validación vs oficial
│   ├── stats_tests.py       # tests e inferencia
│   ├── run_analysis.py      # orquestador -> outputs/tables + resultados.json
│   ├── viz.py               # gráficos 300 DPI (4:5); CHART_ONLY=1 exporta solo el gráfico
│   └── carousel.py          # borrador automático del carrusel (fpdf2)
├── app/streamlit_app.py     # demo interactiva
├── outputs/
│   ├── figures/
│   ├── tables/
│   ├── resultados.json
│   └── carrusel_playas_montevideo.pdf   # carrusel final publicado (10 láminas)
└── requirements.txt
```

## Cómo reproducir

```bash
pip install -r requirements.txt
cd src
python run_analysis.py   # ~5 s
python viz.py
python carousel.py
cd ..
streamlit run app/streamlit_app.py
```

## Stack

Python · pandas · SciPy · statsmodels (OLS con clusters, HAC, logit) · matplotlib · fpdf2 · Streamlit · Plotly

---

**Autor:** Néstor F. Domínguez · Contador Público · MSc Data Science (en curso) · Docente de Analítica de Datos (UCU)
