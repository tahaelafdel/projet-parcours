"""Campagne M12 H6 : cinq runs tout-grand, reprise possible sans toucher aux runs finis."""

import subprocess
import sys
from pathlib import Path

from backend.config import mapping
from experiments.analyze import MATRIX

ROOT = Path("results/m12-openjev")


def main():
    (ROOT / "logs").mkdir(parents=True, exist_ok=True)
    for seed in mapping(MATRIX)["seeds"]:
        folder = ROOT / f"{seed}-openjev"
        if (folder / "run.json").exists():
            continue
        if folder.exists():
            raise RuntimeError(f"Run incomplet à examiner, non écrasé : {folder}")
        print(f"Début {seed}", flush=True)
        with (ROOT / "logs" / f"{seed}.log").open("x", encoding="utf-8") as log:
            result = subprocess.run(
                [
                    sys.executable,
                    "-B",
                    "-m",
                    "experiments.run_hybrid",
                    str(folder),
                    "--seed",
                    str(seed),
                    "--openjev",
                    "open-jev",
                ],
                stdout=log,
                stderr=subprocess.STDOUT,
            )
        if result.returncode:
            raise RuntimeError(f"Run {seed} interrompu, code {result.returncode}")
        print(f"Terminé {seed}", flush=True)


if __name__ == "__main__":
    main()
