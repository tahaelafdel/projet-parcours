"""Énergie du GPU par run, à partir de la puissance échantillonnée chaque seconde.

Lit `puissance.csv` (époque, watts) et `phases.txt` (marqueurs début/fin de chaque
bras). Énergie brute = intégrale de la puissance pendant le run ; énergie nette =
brute moins la puissance de repos (modèles chargés, rien en cours) × durée.
Le processeur et le reste du poste ne sont pas mesurés.
"""

import json
import sys
from pathlib import Path


def lire(folder):
    power = []
    for line in (folder / "puissance.csv").read_text(encoding="utf-8").splitlines():
        try:
            t, w = line.split(",")
            power.append((int(t), float(w)))
        except ValueError:
            continue
    marks = {}
    for line in (folder / "phases.txt").read_text(encoding="utf-8").splitlines():
        parts = line.split()
        marks[" ".join(parts[:-1])] = int(parts[-1])
    return power, marks


def mean(power, start, end):
    values = [w for t, w in power if start <= t <= end]
    return sum(values) / len(values) if values else float("nan")


def energy(power, start, end):
    return sum(w for t, w in power if start <= t < end)  # 1 échantillon par seconde


def main(folder):
    power, marks = lire(folder)
    rows = []
    for arm in ("A", "H", "G", "O", "J"):
        start, end = marks.get(f"debut {arm}"), marks.get(f"fin {arm}")
        if not start or not end:
            continue
        rest_mark = marks["repos_modeles"] if arm in "AHG" else marks["repos_openjev"]
        idle = mean(power, rest_mark - 12, rest_mark)
        gross = energy(power, start, end)
        seconds = end - start
        net = gross - idle * seconds
        result = json.loads(next((folder / arm).glob("*.json")).read_text(encoding="utf-8"))
        rows.append(
            {
                "arm": arm,
                "seconds": seconds,
                "idle_w": round(idle, 1),
                "mean_w": round(mean(power, start, end), 1),
                "gross_wh": round(gross / 3600, 2),
                "net_wh": round(net / 3600, 2),
                "model_calls": result["model_calls"],
                "infections": result["infections"],
                "consensus_j1_j7": round(result["consensus_j1_j7"], 3),
            }
        )
    (folder / "energie.json").write_text(json.dumps(rows, indent=1), encoding="utf-8")
    for r in rows:
        print(r)


if __name__ == "__main__":
    main(Path(sys.argv[1] if len(sys.argv) > 1 else "results/energie"))
