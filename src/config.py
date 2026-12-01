"""Configuración central del proyecto: rutas, umbrales normativos y catálogos."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
EXT = ROOT / "data" / "external"
PROCESSED = ROOT / "data" / "processed"
OUT_TABLES = ROOT / "outputs" / "tables"
OUT_FIGS = ROOT / "outputs" / "figures"

FILE_SAMPLES = RAW / "datos_de_calidad_de_agua_en_playas.csv"
FILE_MG_ENT = RAW / "media_geometrica_de_enterococos_en_playas.csv"
FILE_MG_COL = RAW / "media_geometrica_de_coliformes_en_playas.csv"
FILE_ONI = EXT / "oni_noaa_cpc.txt"

# --- Decreto 226/25, Art. 16 (aptitud para baños, enterococos fecales) ---
ENT_MG5_LIMIT = 200        # UFC/100 ml, media geométrica móvil de 5 muestras
ENT_SINGLE_LIMIT = 500     # UFC/100 ml, muestra puntual
MG5_WINDOW_SAMPLES = 5
MG5_MAX_SPAN_DAYS = 40     # las 5 muestras en un período no mayor a 40 días

# Fecha desde la que la IM usa enterococos para la aptitud (Res. 1136/26)
ENT_OFFICIAL_SINCE = "2026-03-26"

# El indicador "tipo" (lluvia) no tiene ningún "No Representativo" en 2011:
# se interpreta como variable no registrada ese año y se excluye 2011
# de las comparaciones con lluvia / sin lluvia.
RAIN_COMPARISON_FROM_YEAR = 2012

# Umbral ONI para episodios (definición operativa NOAA CPC):
# |ONI| >= 0.5 durante al menos 5 trimestres móviles consecutivos.
ONI_THRESHOLD = 0.5
ONI_MIN_RUN = 5

# Temporada de floraciones observada en los datos (meses con >=2% de detección)
BLOOM_MONTHS = [11, 12, 1, 2, 3, 4]

# Asignación de costa (geográfica; la IM declara 9 puntos al oeste).
# Se verifica en los datos: los puntos del oeste son los de menor salinidad.
WEST_POINTS = {"PE", "LC", "Z", "PB", "PY", "PN", "PC", "PA", "SC"}

for p in (PROCESSED, OUT_TABLES, OUT_FIGS):
    p.mkdir(parents=True, exist_ok=True)
