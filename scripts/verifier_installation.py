"""Vérifie qu'une machine peut lancer FIÈVRE GRISE, niveau par niveau.

    python scripts/verifier_installation.py [--work DOSSIER] [--hash]

Niveau 1 (obligatoire) : moteur, tests, jeu à règles et rejeu.
Niveaux 2 à 5 (facultatifs) : Kafka, modèles sur GPU, embeddings, OpenJEV.
Code de sortie 0 si le niveau 1 est complet.
"""

import argparse
import hashlib
import importlib.metadata
import os
import shutil
import socket
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def line(ok, label, detail=""):
    mark = {True: "OK     ", False: "ABSENT ", None: "INFO   "}[ok]
    print(f"  {mark} {label}" + (f" — {detail}" if detail else ""))
    return bool(ok)


def port_open(port):
    with socket.socket() as probe:
        probe.settimeout(0.5)
        return probe.connect_ex(("127.0.0.1", port)) == 0


def sha256(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1 << 24), b""):
            digest.update(block)
    return digest.hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--work", type=Path, default=ROOT.parent.parent / "work")
    parser.add_argument("--hash", action="store_true", help="Vérifier les empreintes des modèles (lent)")
    args = parser.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    work = Path(os.environ.get("FIEVRE_OPENJEV", args.work))

    print("Niveau 1 · Moteur, jeu à règles et rejeu (obligatoire)")
    core = [line(sys.version_info[:2] in ((3, 11), (3, 12)), "Python 3.11 ou 3.12", sys.version.split()[0])]
    missing = []
    for requirement in (ROOT / "requirements.lock").read_text(encoding="utf-8").split():
        name, _, version = requirement.partition("==")
        try:
            found = importlib.metadata.version(name)
            if found != version:
                missing.append(f"{name} {found} au lieu de {version}")
        except importlib.metadata.PackageNotFoundError:
            missing.append(name)
    core.append(line(not missing, "Dépendances de requirements.lock", ", ".join(missing[:6])))
    for path in ("configs/runs/baseline.yaml", "data/corpus/corvale.json", "schemas/event-v2.json", "apps/godot/project.godot"):
        core.append(line((ROOT / path).exists(), path))
    godot = os.environ.get("FIEVRE_GODOT") or shutil.which("godot") or shutil.which("godot4")
    version = ""
    if godot:
        try:
            version = subprocess.run([godot, "--version"], capture_output=True, text=True, timeout=20).stdout.strip()
        except OSError:
            godot = None
    core.append(line(bool(godot) and version.startswith("4.4"), "Godot 4.4.x (PATH ou FIEVRE_GODOT)", version or "introuvable"))
    archive = ROOT / "data" / "replays" / "Corvale_M10.jsonl"
    line(archive.exists() or None, "Archive de rejeu Corvale_M10.jsonl", str(archive))
    venv = ROOT / ".venv"
    line(venv.exists() or None, "Environnement .venv à la racine", "sinon régler Python dans Paramètres › Simulation")

    print("\nNiveau 2 · Flux Kafka (option « Flux Kafka » du jeu, baseline instrumentée)")
    line(bool(shutil.which("docker")), "Docker", "docker compose up -d --wait kafka")
    line(port_open(19092) or None, "Kafka à l'écoute sur 127.0.0.1:19092", "démarré à la demande par le jeu")

    print("\nNiveau 3 · Modèles génératifs sur GPU (décideurs du jeu)")
    runner = work / "llamacpp-cuda" / ("llama-server.exe" if os.name == "nt" else "llama-server")
    line(runner.exists(), "llama.cpp CUDA", str(runner))
    line(bool(shutil.which("nvidia-smi")), "Carte NVIDIA (nvidia-smi)")
    try:
        import yaml

        models = yaml.safe_load((ROOT / "configs/models/gpu.yaml").read_text(encoding="utf-8"))["models"]
    except Exception as error:  # noqa: BLE001
        models = {}
        line(False, "configs/models/gpu.yaml", str(error))
    for name, model in models.items():
        path = work / "m00-models" / model["file"]
        detail = str(path)
        ok = path.exists()
        if ok and args.hash:
            ok = sha256(path) == model["sha256"]
            detail = "empreinte conforme" if ok else "EMPREINTE DIFFÉRENTE"
        line(ok, f"Modèle {name}", detail)

    print("\nNiveau 4 · Embeddings pour la recherche mémoire")
    line((work / "embeddings" / "bge-m3-q8_0.gguf").exists(), "BGE-M3 (bge-m3-q8_0.gguf)")

    print("\nNiveau 5 · OpenJEV")
    for folder in ("openjev-src", "openjev-venv", "openjev-checkpoint-local", "openjev-qwen-base"):
        line((work / folder).exists(), folder)

    print()
    if all(core):
        print("Niveau 1 complet : le jeu à règles, le rejeu et les tests peuvent tourner.")
        return 0
    print("Niveau 1 incomplet : corriger les lignes ABSENT ci-dessus.")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
