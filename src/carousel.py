"""Carrusel PDF para LinkedIn (1080x1350, 4:5) generado con fpdf2.
Requiere haber corrido run_analysis.py y viz.py.   python carousel.py
"""
import json
from pathlib import Path

from fpdf import FPDF

from config import OUT_FIGS, OUT_TABLES, ROOT

W, H = 1080, 1350
INK, INK2, ACCENT, BG2 = (25, 25, 25), (102, 102, 102), (37, 125, 224), (244, 246, 249)
# Fuentes TTF candidatas (regular, bold): Linux, Windows, macOS. Se usa la primera que exista.
FONT_CANDIDATES = [
    ("/usr/share/fonts/truetype/google-fonts/Poppins-Regular.ttf", "/usr/share/fonts/truetype/google-fonts/Poppins-Bold.ttf"),
    ("C:/Windows/Fonts/segoeui.ttf", "C:/Windows/Fonts/segoeuib.ttf"),
    ("C:/Windows/Fonts/arial.ttf", "C:/Windows/Fonts/arialbd.ttf"),
    ("/Library/Fonts/Arial.ttf", "/Library/Fonts/Arial Bold.ttf"),
    ("/System/Library/Fonts/Supplemental/Arial.ttf", "/System/Library/Fonts/Supplemental/Arial Bold.ttf"),
    ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
]
AUTHOR = "Néstor Fabian Domínguez · Data Analytics & ML"

res = json.loads((OUT_TABLES.parent / "resultados.json").read_text(encoding="utf-8"))


def n(x, d=0):
    return f"{x:,.{d}f}".replace(",", "X").replace(".", ",").replace("X", ".")


class Carousel(FPDF):
    def __init__(self):
        super().__init__(unit="pt", format=(W, H))
        self.set_auto_page_break(False)
        self.set_margins(80, 80, 80)
        reg, bold = next(((r, b) for r, b in FONT_CANDIDATES if Path(r).exists() and Path(b).exists()),
                         (None, None))
        if reg is None:
            raise FileNotFoundError("No encontré una fuente TTF: agregá una ruta en FONT_CANDIDATES.")
        self.add_font("Main", "", reg)
        self.add_font("Main", "B", bold)
        self.f = "Main"
        self.total = 0

    def footer_bar(self, i):
        self.set_font(self.f, "", 20)
        self.set_text_color(*INK2)
        self.set_xy(80, H - 70)
        self.cell(600, 30, AUTHOR)
        self.set_xy(W - 280, H - 70)
        self.cell(200, 30, f"{i} / {self.total}", align="R")

    def text_slide(self, i, kicker, title, body, big=None):
        self.add_page()
        self.set_fill_color(*BG2); self.rect(0, 0, W, H, "F")
        self.set_fill_color(*ACCENT); self.rect(80, 150, 90, 10, "F")
        self.set_xy(80, 185)
        self.set_font(self.f, "B", 26); self.set_text_color(*ACCENT)
        self.cell(0, 40, kicker.upper())
        self.set_xy(80, 245)
        self.set_font(self.f, "B", 72); self.set_text_color(*INK)
        self.multi_cell(W - 160, 84, title, align="L")
        y = self.get_y() + 40
        if big:
            self.set_xy(80, y)
            self.set_font(self.f, "B", 150); self.set_text_color(*ACCENT)
            self.cell(0, 170, big)
            y += 200
        self.set_xy(80, y)
        self.set_font(self.f, "", 40); self.set_text_color(*INK2)
        self.multi_cell(W - 160, 60, body, align="L")
        self.footer_bar(i)

    def figure_slide(self, i, png):
        self.add_page()
        self.image(str(OUT_FIGS / png), x=0, y=0, w=W, h=H)
        self.set_fill_color(255, 255, 255); self.rect(W - 170, H - 62, 170, 62, "F")
        self.set_font(self.f, "", 20); self.set_text_color(*INK2)
        self.set_xy(W - 280, H - 50); self.cell(200, 30, f"{i} / {self.total}", align="R")


def build(path=ROOT / "outputs" / "carrusel_borrador_fpdf.pdf"):
    c = res["cobertura"]; lg = res["cianobacterias_logit"]; sal = res["salinidad_enso"]["por_fase"]
    slides = [
        ("text", dict(kicker="Datos abiertos · Montevideo",
                      title="¿Qué tan limpias están las playas de Montevideo?",
                      body=f"{n(c['muestras'])} muestras, 16 años. Qué cambia con la lluvia y con El Niño.")),
        ("text", dict(kicker="El dataset",
                      title="22 puntos de muestreo, 2011–2026",
                      body="Enterococos, coliformes, salinidad y cianobacterias (Intendencia de Montevideo).\n\n"
                           "Cruzado con el índice ONI de NOAA para identificar El Niño y La Niña.")),
        ("fig", "fig1_aptitud_por_playa.png"),
        ("fig", "fig2_lluvia_enterococos.png"),
        ("fig", "fig3_aptitud_verano_enso.png"),
        ("fig", "fig4_enso_salinidad.png"),
        ("fig", "fig5_cianobacterias_por_fase.png"),
        ("fig", "fig6_cianobacterias_temporadas.png"),
        ("text", dict(kicker="Una cadena, no una flecha",
                      title="¿Por qué el ONI predice peor las floraciones que la salinidad?",
                      body="ONI  >  agua dulce  >  floraciones.\n\n"
                           "Entre veranos, ONI y salinidad van muy juntos (correlación −0,84). "
                           "Pero las floraciones dependen de más factores. Cada eslabón suma ruido.\n\n"
                           "El ONI avisa meses antes; la salinidad confirma.")),
        ("text", dict(kicker="Lo que me llevo",
                      title="Tres decisiones que salen de los datos",
                      body="1. Después de llover, no bañarse por 24 h, como indica la bandera sanitaria. "
                           "Los datos lo justifican.\n"
                           "2. Verano con El Niño: más días no aptos y más cianobacterias.\n"
                           "3. El ONI da el aviso temprano; la salinidad, la confirmación.")),
        ("text", dict(kicker="Límites del análisis",
                      title="Lo que este análisis no dice",
                      body="Enterococos sin validación regulatoria completa. Decreto aplicado retroactivamente.\n"
                           "Solo 14 veranos: la relación ENSO–floraciones es exploratoria, no causal.")),
        ("text", dict(kicker="Tu turno",
                      title="Código, datos y método en el repo (primer comentario)",
                      body="¿Qué otra variable sumarías para anticipar floraciones?")),
    ]
    pdf = Carousel()
    pdf.total = len(slides)
    for i, (kind, payload) in enumerate(slides, start=1):
        pdf.figure_slide(i, payload) if kind == "fig" else pdf.text_slide(i, **payload)
    pdf.output(str(path))
    print("ok", path)


if __name__ == "__main__":
    build()
