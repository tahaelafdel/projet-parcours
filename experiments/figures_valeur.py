"""Figures de docs/valeur_ajoutee.md, en SVG, sans dépendance.

Les valeurs viennent des tableaux de docs/resultats_conformite.md (campagnes E5,
E5-bis, C5, A2 et O/J, cinq graines, 60 habitants, 14 jours). Les fichiers de
résultats bruts (results/) ne sont pas versionnés : les nombres sont recopiés ici.
Lancer : python -B -m experiments.figures_valeur
"""

from pathlib import Path

OUT = Path("docs/figures")
TEXT, MUTED, GRID = "#191919", "#666666", "#e4e4e4"
BLUE, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"
SEEDS = ["4207", "7301", "16033", "26171", "58757"]
FONT = "font-family='Segoe UI, Helvetica, Arial, sans-serif'"


def svg(width, height, body):
    return (
        f"<svg xmlns='http://www.w3.org/2000/svg' width='{width}' height='{height}' "
        f"viewBox='0 0 {width} {height}' {FONT}>"
        f"<rect width='100%' height='100%' fill='#ffffff'/>{body}</svg>\n"
    )


def text(x, y, value, size=13, color=TEXT, anchor="start", weight="normal"):
    return (
        f"<text x='{x}' y='{y}' font-size='{size}' fill='{color}' "
        f"text-anchor='{anchor}' font-weight='{weight}'>{value}</text>"
    )


def bars(x0, y0, width, height, title, unit, rows, step=None):
    """Barres horizontales, une seule série : libellé, valeur, texte affiché."""
    top = max(value for _, value, _ in rows) or 1
    body = text(x0, y0, title, 15, weight="600") + text(x0, y0 + 18, unit, 12, MUTED)
    row_h = (height - 40) / len(rows)
    label_w = 150
    for i, (label, value, shown) in enumerate(rows):
        y = y0 + 40 + i * row_h
        length = (width - label_w - 70) * value / top
        body += text(x0, y + row_h / 2 + 4, label, 13)
        if length > 0:
            body += (
                f"<rect x='{x0 + label_w}' y='{y + row_h * 0.2}' width='{length:.1f}' "
                f"height='{row_h * 0.6:.1f}' rx='4' fill='{BLUE}'/>"
            )
        body += text(x0 + label_w + length + 8, y + row_h / 2 + 4, shown, 13)
    return body


def figure_cout():
    rows_calls = [
        ("Règles", 0, "0"),
        ("Hybride (18 confiés)", 504, "504"),
        ("18 confiés au 4B", 504, "504"),
        ("Tout grand (60 au 4B)", 1680, "1 680"),
    ]
    rows_energy = [
        ("Règles", 0, "≈ 0"),
        ("Hybride (18 confiés)", 1.5, "1,5 Wh"),
        ("18 confiés au 4B", 2.8, "2,8 Wh"),
        ("Tout grand (60 au 4B)", 8.2, "8,2 Wh"),
    ]
    body = text(
        24,
        34,
        "Combien coûte un run selon le nombre et la taille des modèles",
        18,
        weight="600",
    )
    body += bars(
        24,
        70,
        460,
        230,
        "Appels de modèle par run",
        "moyenne de 5 graines, 14 jours",
        rows_calls,
    )
    body += bars(
        520,
        70,
        460,
        230,
        "Énergie nette du GPU par run",
        "RTX 5060, moyenne de 5 graines (E5-bis)",
        rows_energy,
    )
    body += text(
        24,
        330,
        "Hybride : 6 habitants Gemma 3 4B, 12 Gemma 3 1B, 42 aux règles. Tout grand : 60 habitants Gemma 3 4B.",
        12,
        MUTED,
    )
    return svg(1000, 345, body)


def dots(x0, y0, width, height, title, series, low, high, note=""):
    """Points par graine : une ligne par graine, une couleur par bras."""
    body = text(x0, y0, title, 15, weight="600")
    plot_x, plot_w = x0 + 70, width - 90
    row_h = (height - 60) / len(SEEDS)

    def px(v):
        return plot_x + plot_w * (v - low) / (high - low)

    for tick in range(low, high + 1, 10):
        body += f"<line x1='{px(tick):.1f}' x2='{px(tick):.1f}' y1='{y0 + 30}' y2='{y0 + 30 + row_h * 5}' stroke='{GRID}'/>"
        body += text(px(tick), y0 + 48 + row_h * 5, tick, 12, MUTED, "middle")
    body += text(
        plot_x + plot_w / 2,
        y0 + 66 + row_h * 5,
        "infections cumulées à J14",
        12,
        MUTED,
        "middle",
    )
    for i, seed in enumerate(SEEDS):
        y = y0 + 30 + row_h * (i + 0.5)
        body += text(x0, y + 4, f"graine {seed}", 12, MUTED)
        # Chaque bras a sa sous-ligne : des valeurs égales restent visibles.
        for k, (_, color, values) in enumerate(series):
            dy = (k - (len(series) - 1) / 2) * 10
            body += f"<circle cx='{px(values[i]):.1f}' cy='{y + dy:.1f}' r='6' fill='{color}' stroke='#ffffff' stroke-width='2'/>"
    legend_x = x0
    for name, color, _ in series:
        body += f"<circle cx='{legend_x + 6}' cy='{y0 + 92 + row_h * 5}' r='6' fill='{color}'/>"
        body += text(legend_x + 18, y0 + 96 + row_h * 5, name, 13)
        legend_x += 30 + 8 * len(name)
    if note:
        body += text(x0, y0 + 122 + row_h * 5, note, 12, MUTED)
    return body


def figure_infections():
    series = [
        ("Règles", BLUE, [39, 59, 36, 50, 58]),
        ("Hybride", ORANGE, [31, 47, 40, 53, 53]),
        ("Tout grand", AQUA, [51, 47, 45, 53, 53]),
    ]
    body = dots(
        24,
        34,
        640,
        300,
        "Même ville, mêmes graines : infections selon les décideurs",
        series,
        20,
        70,
        "Consensus J1–J7 identique dans les trois bras (0,407). Précautions finales : hybride 0,57, tout grand 1,00.",
    )
    return svg(680, 470, body)


def figure_temps():
    series = [
        ("Synchrone", BLUE, [39, 58, 26, 46, 54]),
        ("Asynchrone", ORANGE, [39, 58, 36, 54, 60]),
    ]
    body = dots(
        24,
        34,
        640,
        300,
        "Le mode de temps change l'épidémie (campagne C5)",
        series,
        20,
        70,
        "Asynchrone : décisions en retard de 5,6 à 7 h simulées, 20 % de décisions en moins, durée −11 %.",
    )
    return svg(680, 470, body)


def figure_exactitude():
    rows = [
        ("Règles", 0.50, "0,50"),
        ("Gemma 1B + OpenJEV", 0.604, "0,60"),
        ("Phi-4 mini autonome", 0.61, "0,61"),
    ]
    body = text(
        24,
        34,
        "Les habitants confiés à un modèle adoptent plus souvent la vraie cause",
        18,
        weight="600",
    )
    body += bars(
        24,
        70,
        640,
        180,
        "Exactitude finale des croyances",
        "part des habitants qui croient la cause réelle, moyenne de 5 graines",
        rows,
    )
    body += text(
        24,
        276,
        "Mais le consensus baisse (−0,02 à −0,12) : messages parfois déformés et rumeur du puits adoptée en bas quartier.",
        12,
        MUTED,
    )
    return svg(680, 292, body)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for name, make in [
        ("cout_modeles", figure_cout),
        ("infections_decideurs", figure_infections),
        ("temps_sync_async", figure_temps),
        ("exactitude_croyances", figure_exactitude),
    ]:
        (OUT / f"{name}.svg").write_text(make(), encoding="utf-8")
        print(OUT / f"{name}.svg")


if __name__ == "__main__":
    main()
