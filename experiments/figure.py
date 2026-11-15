"""Trace les différences appariées du contraste bulletin."""

import csv
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


def plot(output):
    with (output / "paired.csv").open(newline="", encoding="utf-8") as stream:
        pairs = list(csv.DictReader(stream))
    image = Image.new("RGB", (820, 140 + 48 * len(pairs)), "#f7f8fa")
    draw = ImageDraw.Draw(image)
    font = ImageFont.load_default(size=17)
    draw.text(
        (30, 22), "Corvale · Bulletin J2 moins bulletin J4", fill="#17263b", font=font
    )
    columns = (
        ("delta_accuracy", "Exactitude (points %)", 310, 100),
        ("delta_contacts", "Contacts cumulés", 640, 1),
    )
    for field, title, center, scale in columns:
        values = [float(row[field]) * scale for row in pairs]
        limit = max((abs(value) for value in values), default=0) or 1
        draw.text((center - 95, 65), title, fill="#17263b", font=font)
        draw.line((center, 102, center, 105 + 48 * len(pairs)), fill="#b2bccb")
        for i, (pair, value) in enumerate(zip(pairs, values, strict=True)):
            y = 112 + 48 * i
            if field == "delta_accuracy":
                draw.text((30, y), pair["seed"], fill="#17263b", font=font)
            end = center + round(100 * value / limit)
            draw.rectangle(
                (min(center, end), y, max(center, end), y + 16), fill="#287b78"
            )
            draw.text(
                (max(center, end) + 8, y),
                f"{value:+.2f}" if scale == 100 else f"{value:+.0f}",
                fill="#17263b",
                font=font,
            )
    folder = output / "figures"
    folder.mkdir(exist_ok=True)
    image.save(folder / "bulletin.png")


def plot_hybrid(output):
    with (output / "hybrid_paired.csv").open(newline="", encoding="utf-8") as stream:
        rows = list(csv.DictReader(stream))
    image = Image.new("RGB", (820, 165 + 42 * len(rows)), "#f7f8fa")
    draw = ImageDraw.Draw(image)
    font = ImageFont.load_default(size=16)
    draw.text((30, 22), "Corvale · Hybride moins règles", fill="#17263b", font=font)
    draw.text(
        (30, 55),
        "Consensus moyen J1–J7, en points de pourcentage",
        fill="#17263b",
        font=font,
    )
    values = [100 * float(row["delta_consensus_j1_j7"]) for row in rows]
    limit = max(5, *(abs(value) for value in values))
    origin = 415
    for marker in (-5, 0, 5):
        x = origin + round(245 * marker / limit)
        draw.line((x, 104, x, 118 + 42 * len(rows)), fill="#9ba9b7")
        draw.text((x - 8, 82), str(marker), fill="#40536b", font=font)
    for index, (row, value) in enumerate(zip(rows, values, strict=True)):
        y = 112 + index * 42
        end = origin + round(245 * value / limit)
        colour = "#287b78" if row["eligible"] == "True" else "#657487"
        draw.text((30, y), row["seed"], fill="#17263b", font=font)
        draw.rectangle((min(origin, end), y + 3, max(origin, end), y + 15), fill=colour)
        draw.text((680, y), f"{value:+.2f}", fill=colour, font=font)
    folder = output / "figures"
    folder.mkdir(exist_ok=True)
    image.save(folder / "hybrid.png")


if __name__ == "__main__":
    output = Path(sys.argv[1] if len(sys.argv) > 1 else "results")
    plot(output)
    if (output / "hybrid_paired.csv").exists():
        plot_hybrid(output)
