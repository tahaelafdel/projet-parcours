"""Exécute la campagne d'ablation RAG appariée et vérifie sa provenance."""

import hashlib
import json
import subprocess
import sys
from pathlib import Path

from backend.api.app import MODEL_CONFIG
from backend.config import mapping
from experiments.analyze import MATRIX
from experiments.analyze_rag import main as analyze

ROOT = Path("results/m12-rag")


def hash_file(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def main():
    ROOT.mkdir(parents=True)
    files = [
        *Path("backend").rglob("*.py"),
        *Path("configs").rglob("*.yaml"),
        *Path("data/corpus").glob("*.json"),
        Path("experiments/hybrid.py"),
        Path("experiments/run_hybrid.py"),
        Path("experiments/analyze_rag.py"),
        Path("experiments/rag_campaign.py"),
        Path("docs/experiment_rag_m12.md"),
    ]
    fingerprints = {path.as_posix(): hash_file(path) for path in sorted(files)}
    models = mapping(MODEL_CONFIG)
    for size in ("1b", "4b"):
        path = Path(f"../../work/m00-models/gemma3-{size}.gguf")
        expected = models["small" if size == "1b" else "large"]["sha256"]
        if hash_file(path) != expected:
            raise ValueError(f"Empreinte incorrecte : {path}")
    (ROOT / "provenance.json").write_text(
        json.dumps({"sha256": fingerprints, "models": models}, indent=2),
        encoding="utf-8",
    )
    logs = ROOT / "logs"
    logs.mkdir()
    for index, seed in enumerate(mapping(MATRIX)["seeds"]):
        order = ("with", "without") if index % 2 == 0 else ("without", "with")
        for condition in order:
            for path, expected in fingerprints.items():
                if hash_file(Path(path)) != expected:
                    raise ValueError(f"Fichier modifié pendant la campagne : {path}")
            folder = ROOT / f"{seed}-{condition}"
            args = [
                sys.executable,
                "-B",
                "-m",
                "experiments.run_hybrid",
                str(folder),
                "--seed",
                str(seed),
            ]
            if condition == "without":
                args.append("--without-retrieval")
            print(f"Début {seed} {condition}", flush=True)
            with (logs / f"{seed}-{condition}.log").open("x", encoding="utf-8") as log:
                result = subprocess.run(args, stdout=log, stderr=subprocess.STDOUT)
            if result.returncode:
                raise RuntimeError(
                    f"Run {seed} {condition} interrompu, code {result.returncode}"
                )
            print(f"Terminé {seed} {condition}", flush=True)
        analyze()
    print("Campagne RAG terminée", flush=True)


if __name__ == "__main__":
    main()
