"""Índice ONI (NOAA CPC): lectura, clasificación de episodios y unión mensual."""
import pandas as pd

from config import FILE_ONI, ONI_THRESHOLD, ONI_MIN_RUN

# Trimestre móvil -> mes central (DJF -> enero, ..., NDJ -> diciembre)
SEASON_CENTER = {"DJF": 1, "JFM": 2, "FMA": 3, "MAM": 4, "AMJ": 5, "MJJ": 6,
                 "JJA": 7, "JAS": 8, "ASO": 9, "SON": 10, "OND": 11, "NDJ": 12}


def _runs(mask: pd.Series):
    """Devuelve (inicio, fin, largo, toca_el_final) de cada racha True consecutiva."""
    runs, start = [], None
    vals = mask.tolist()
    for i, v in enumerate(vals + [False]):
        if v and start is None:
            start = i
        elif not v and start is not None:
            runs.append((start, i - 1, i - start, i - 1 == len(vals) - 1))
            start = None
    return runs


def load_oni(path=FILE_ONI) -> pd.DataFrame:
    oni = pd.read_csv(path, sep=r"\s+")
    oni["mes"] = oni["SEAS"].map(SEASON_CENTER)
    oni["periodo"] = pd.PeriodIndex.from_fields(year=oni["YR"], month=oni["mes"], freq="M")
    oni = oni.rename(columns={"ANOM": "oni"})[["periodo", "SEAS", "oni"]].reset_index(drop=True)

    oni["fase"] = "Neutral"
    for label, mask in (("El Niño", oni["oni"] >= ONI_THRESHOLD),
                        ("La Niña", oni["oni"] <= -ONI_THRESHOLD)):
        for s, e, n, at_end in _runs(mask):
            if n >= ONI_MIN_RUN:
                oni.loc[s:e, "fase"] = label
            elif at_end:
                # Racha abierta al final de la serie: todavía no puede cumplir el
                # criterio de 5 trimestres. Se marca como provisional, no como episodio.
                oni.loc[s:e, "fase"] = f"{label} (provisional)"
    return oni


def attach_oni(df: pd.DataFrame, oni: pd.DataFrame, lag_months: int = 0) -> pd.DataFrame:
    """Une el ONI del mes (t - lag) a cada muestra."""
    o = oni[["periodo", "oni", "fase"]].copy()
    o["periodo"] = o["periodo"] + lag_months
    suffix = "" if lag_months == 0 else f"_lag{lag_months}"
    o = o.rename(columns={"oni": f"oni{suffix}", "fase": f"fase{suffix}"})
    return df.merge(o, on="periodo", how="left")


def episodes_table(oni: pd.DataFrame) -> pd.DataFrame:
    o = oni.copy()
    o["grp"] = (o["fase"] != o["fase"].shift()).cumsum()
    ep = (o[o["fase"] != "Neutral"].groupby("grp")
          .agg(fase=("fase", "first"), desde=("periodo", "min"), hasta=("periodo", "max"),
               trimestres=("oni", "size"), oni_pico=("oni", lambda s: s.loc[s.abs().idxmax()]))
          .reset_index(drop=True))
    return ep


if __name__ == "__main__":
    o = load_oni()
    print(episodes_table(o).to_string())
