"""Trace les durées et estimations carbone des runs M11 (Pillow)."""

import csv
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


def plot(folder):
    with (folder / "costs.csv").open(newline="", encoding="utf-8") as stream:
        costs = list(csv.DictReader(stream))
    with (folder / "carbon.csv").open(newline="", encoding="utf-8") as stream:
        carbon = {row["run_id"]: row for row in csv.DictReader(stream)}
    for row in costs:
        row["emissions_gco2eq"] = carbon[row["run_id"]]["emissions_gco2eq"]
    image = Image.new("RGB", (900, 215 + 50 * len(costs)), "#f7f8fa")
    draw = ImageDraw.Draw(image)
    text = ImageFont.load_default(size=16)
    heading = ImageFont.load_default(size=23)
    draw.text((32, 25), "Corvale · Coût des runs", fill="#17263b", font=heading)
    draw.text(
        (32, 64),
        "Durée murale et estimations CodeCarbon en mode machine",
        fill="#40536b",
        font=text,
    )
    labels = {
        "rules": "Règles",
        "episode": "Gemma · épisode",
        "scheduled": "Gemma · horaire",
        "rules_reduced": "Règles · 12 agents",
        "all_large": "Gemma 4B · 12 agents",
    }
    specs = (
        ("duration_s", "Durée du run (s)", 245, 2, "#237978"),
        ("emissions_gco2eq", "Émissions estimées (gCO₂eq)", 580, 3, "#965426"),
    )
    for field, title, x, precision, colour in specs:
        maximum = (
            max((float(row[field]) for row in costs if row[field]), default=1) or 1
        )
        draw.text((x, 108), title, fill="#17263b", font=text)
        for i, row in enumerate(costs):
            y = 146 + i * 50
            if x == 245:
                draw.text((32, y), labels[row["policy"]], fill="#17263b", font=text)
            if not row[field]:
                draw.text((x, y), "Non mesuré", fill="#40536b", font=text)
                continue
            value = float(row[field])
            end = x + round(210 * value / maximum)
            draw.rectangle((x, y + 3, end, y + 17), fill=colour)
            draw.text((end + 8, y), f"{value:.{precision}f}", fill="#17263b", font=text)
    image.save(folder / "comparaison.png")


if __name__ == "__main__":
    plot(Path(sys.argv[1] if len(sys.argv) > 1 else "results"))
