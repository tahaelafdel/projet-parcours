"""Vérifie et archive les cinq paires synchrones M12."""

import sys
from hashlib import sha256
from pathlib import Path
from subprocess import run
from zipfile import ZIP_DEFLATED, ZipFile

from backend.config import mapping
from experiments.analyze import MATRIX
from experiments.analyze_hybrid import analyze


def package(output, target, figure_python):
    folders = [
        output / "runs" / f"{condition}-{seed}"
        for seed in mapping(MATRIX)["seeds"]
        for condition in ("A", "B")
    ]
    reports = [
        output / f"hybrid_{name}.csv" for name in ("summary", "paired", "dispersion")
    ] + [output / "figures" / "hybrid.png"]
    if any(not (folder / "run.json").is_file() for folder in folders):
        raise ValueError("Les cinq paires doivent être terminées")
    analyze(output)
    run([figure_python, "-B", "-m", "experiments.figure", str(output)], check=True)
    originals = [sha256(path.read_bytes()).hexdigest() for path in reports]
    analyze(output)
    run([figure_python, "-B", "-m", "experiments.figure", str(output)], check=True)
    if [sha256(path.read_bytes()).hexdigest() for path in reports] != originals:
        raise RuntimeError("La régénération des rapports a divergé")
    sources = [
        *Path("backend").rglob("*.py"),
        *Path("configs").rglob("*.yaml"),
        *Path("experiments").glob("*.py"),
        *Path("data/corpus").glob("*.json"),
        Path("requirements.lock"),
        Path("docs/experiment_plan.md"),
        Path("docs/experiment_hybrid_m12.md"),
        output / "hybrid_provenance.json",
    ]
    with ZipFile(target, "x", compression=ZIP_DEFLATED) as archive:
        for path in (
            *reports,
            *sources,
            *(path for folder in folders for path in folder.glob("*")),
        ):
            archive.write(path, path.as_posix())
    with ZipFile(target) as archive:
        if archive.testzip():
            raise RuntimeError("Archive M12 corrompue")


if __name__ == "__main__":
    package(
        Path("results"),
        Path("../Corvale_M12_Hybride.zip"),
        sys.argv[1] if len(sys.argv) > 1 else sys.executable,
    )
