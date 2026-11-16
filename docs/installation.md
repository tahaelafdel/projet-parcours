# Installation sur une autre machine

L’installation se fait par niveaux. Le niveau 1 suffit pour valider le socle : jeu à règles, inspection, injection d’événement, rejeu et tests. Les niveaux suivants ajoutent Kafka, les modèles sur GPU, les embeddings et OpenJEV. Après chaque niveau, lancer :

```text
python scripts/verifier_installation.py
```

Le script indique, niveau par niveau, ce qui est présent et ce qui manque. Ajouter `--hash` pour vérifier les empreintes SHA-256 des modèles, et `--work DOSSIER` si les modèles ne sont pas dans `../../work`.

## Niveau 1 · Moteur, jeu à règles et rejeu

1. Installer Python 3.11 ou 3.12 et Godot 4.4.1 (binaire officiel, sur le PATH ou désigné par `FIEVRE_GODOT`).
2. À la racine du dépôt : `python -m venv .venv`, puis `.venv/Scripts/python -m pip install -r requirements.lock` (sous Linux : `.venv/bin/python`).
3. Tests : `.venv/Scripts/python -B -m unittest discover -s tests`.
4. Jeu : `godot --path apps/godot`. Le jeu trouve Python dans `.venv` et lance lui-même la simulation.
5. Rejeu : dans le menu, **Rejouer une archive**, puis choisir `Corvale_M10.jsonl` (fourni avec la release, à placer à côté du dossier du dépôt ou à désigner dans **Paramètres › Simulation**).

Au premier lancement, Godot importe le projet : attendre la fin de l’import, ou lancer une fois `godot --headless --path apps/godot --import`.

## Niveau 2 · Kafka

Installer Docker Desktop (ou Docker Engine). Le jeu démarre le conteneur du projet quand l’option **Flux Kafka** est cochée ; on peut aussi le lancer à la main avec `docker compose up -d --wait kafka`. Port utilisé : 127.0.0.1:19092.

## Niveau 3 · Modèles génératifs sur GPU

Carte NVIDIA avec pilote récent (CUDA 13.5 pour les séries RTX 50). Créer un dossier de travail, par défaut `../../work` depuis la racine du dépôt :

- `work/llamacpp-cuda/` : contenu des archives `llama-b12421-bin-win-cuda-13.5-x64.zip` et `cudart-llama-bin-win-cuda-13.5-x64.zip` de la release `b12421` de [llama.cpp](https://github.com/ggml-org/llama.cpp/releases/tag/b12421) (630 Mo au total).
- `work/m00-models/` : fichiers GGUF nommés comme dans `configs/models/gpu.yaml` (`gemma3-1b.gguf`, `gemma3-4b.gguf`, `llama3.2-3b.gguf`, `phi4-mini.gguf`, `qwen3-4b.gguf`). Ils viennent des archives Ollama des modèles correspondants ; leurs empreintes sont dans ce fichier.

Sans carte NVIDIA, le jeu reste utilisable avec les règles ; le pilote Gemma sur processeur (`docs/modeles_m06.md`) reste possible.

## Niveau 4 · Embeddings

Placer `bge-m3-q8_0.gguf` (dépôt `ggml-org/bge-m3-Q8_0-GGUF`, révision `9eba04c`, 635 Mo, SHA-256 `aa473d51f451a22f0fcf39ba3330c14bed38a385712b1113440f69df4047a173`) dans `work/embeddings/`. Sans ce fichier, la recherche mémoire utilise sa version lexicale et conceptuelle.

## Niveau 5 · OpenJEV

Voir `docs/actions_m07.md`, section « Activation d’OpenJEV » : dépôt Open-Jev au commit épinglé dans `work/openjev-src`, environnement PyTorch dans `work/openjev-venv`, checkpoint et poids Qwen de base. OpenJEV est facultatif.

## Si les chemins diffèrent

Tous les chemins se règlent dans le jeu (**Paramètres › Simulation**) ou par variables d’environnement : `FIEVRE_PYTHON`, `FIEVRE_PROJET`, `FIEVRE_OPENJEV` (dossier de travail), `FIEVRE_GODOT` (pour le script de vérification).
