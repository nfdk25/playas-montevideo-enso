"""ETL: carga, tipado y enriquecimiento de las muestras de playas de Montevideo."""
import numpy as np
import pandas as pd

from config import FILE_SAMPLES, WEST_POINTS, PROCESSED

CYANO_ORDER = ["Ausencia", "Presencia", "Espuma"]


def load_samples(path=FILE_SAMPLES) -> pd.DataFrame:
    df = pd.read_csv(path)
    df["fecha"] = pd.to_datetime(df["fecha_muestra"], format="%Y-%m-%d %H:%M")
    df["dia"] = df["fecha"].dt.normalize()
    df["anio"] = df["fecha"].dt.year
    df["mes"] = df["fecha"].dt.month
    df["periodo"] = df["fecha"].dt.to_period("M")
    df["punto"] = df["desc_abreviada_punto"]
    df["costa"] = np.where(df["punto"].isin(WEST_POINTS), "Oeste", "Este")
    df["lluvia"] = df["tipo"].eq("No Representativo")

    df["ciano_nivel"] = pd.Categorical(df["cianobacterias"], categories=CYANO_ORDER, ordered=True)
    df["ciano_codigo"] = df["ciano_nivel"].cat.codes.replace(-1, np.nan)
    df["floracion"] = df["cianobacterias"].isin(["Presencia", "Espuma"]).astype(float)
    df.loc[df["cianobacterias"].isna(), "floracion"] = np.nan

    # Escala log10 para indicadores fecales (distribución log-normal, valores 2 a 1.5e6)
    for col in ("enterococos", "coliformes"):
        df[f"log_{col}"] = np.log10(df[col].where(df[col] > 0))

    # Anomalía de salinidad: desvío respecto a la climatología punto x mes calendario
    clim = df.groupby(["punto", "mes"])["salinidad"].transform("mean")
    df["sal_anom"] = df["salinidad"] - clim

    df = df.sort_values(["punto", "fecha"]).reset_index(drop=True)
    return df


def quality_report(df: pd.DataFrame) -> pd.DataFrame:
    """Completitud por variable y año (para documentar sesgos de cobertura)."""
    cols = ["enterococos", "coliformes", "salinidad", "cianobacterias", "turbidez", "temperatura", "ph"]
    rep = df.groupby("anio")[cols].apply(lambda g: g.notna().mean()).round(3)
    rep.insert(0, "n_muestras", df.groupby("anio").size())
    rep["pct_lluvia"] = df.groupby("anio")["lluvia"].mean().round(3)
    return rep


if __name__ == "__main__":
    d = load_samples()
    d.to_csv(PROCESSED / "muestras_limpias.csv", index=False)
    print(d.shape)
    print(quality_report(d))
