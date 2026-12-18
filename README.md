# FIÈVRE GRISE

**Vidéo du scénario (3 à 5 min) : _lien à ajouter_**

Corvale est une petite ville fictive. Une fièvre inconnue s'y propage, avec deux récits concurrents sur sa cause : le bulletin du dispensaire et une rumeur sur le puits. Chaque habitant est un agent. Il circule, rencontre ses voisins, reçoit des messages, se souvient, croit l'un des récits et choisit chaque matin et chaque soir sa conduite : continuer, réduire ses contacts, s'isoler ou consulter. Le moteur Python simule l'épidémie et les croyances. Godot affiche la ville en pixel art.

**Notre question.** Que change le fait de confier des habitants à des modèles de langage locaux plutôt qu'à des règles ? Et combien de modèles faut-il, de quelle taille, et dans quel mode de temps ? Les réponses mesurées sont dans [la valeur ajoutée des modèles](docs/valeur_ajoutee.md).

## Ce que contient le dépôt

| Demandé | Où |
|---|---|
| Lancer sur une autre machine : prérequis, commande, agents, mode, modèles | Ce README ([Prérequis](#prérequis), [Lancer](#lancer)) et [installation](docs/installation.md) |
| Schéma de l'architecture : composants, flux d'événements, stockage | [Architecture](docs/architecture.md), [schéma complet](docs/architecture_complete.svg), [flux d'une décision](docs/schemas/2_flux_decision.svg) |
| Justification des choix techniques : options, décision, mesures | [Choix techniques](docs/architecture_decisions.md) |
| Contrat d'événements : topics et schémas | [Contrat d'événements](docs/contrat_evenements.md) et `schemas/` (`event-v1`, `event-v2`, `event-v3`, `invalid-v1`) |
| Corpus fictif du monde | [`data/corpus/`](data/corpus/README.md) |
| Run enregistré, rejouable sans LLM | `data/replays/Corvale_modeles_4207.jsonl` et `Corvale_M10.jsonl`, `python -B -m backend replay` |
| Rapport technique | [Rapport technique](docs/rapport_technique.md) |

## Paramètres d'un run

| Paramètre | Valeurs |
|---|---|
| Nombre d'agents | 20 à 120 habitants, 60 par défaut (7 profils, 2 quartiers) |
| Mode de temps | **Synchrone** (le monde attend les décisions, par défaut) ou **asynchrone** (le monde avance, les réponses arrivent en retard) |
| Horloge | 1 pas = 1 heure simulée ; décisions à 8 h et 16 h ; scénario de 14 jours (336 pas) |
| Décideurs | Règles (par défaut) ou modèles locaux servis par llama.cpp sur GPU : Gemma 3 1B, Gemma 3 4B, Llama 3.2 3B, Phi-4 mini, Qwen3 4B. 30 % ou 100 % des habitants peuvent leur être confiés |
| Mémoire | Recherche dans les souvenirs datés de l'habitant, avec embeddings BGE-M3 (version lexicale si le modèle est absent) |
| Événements | Kafka (Docker), 4 topics, schémas JSON versionnés |

## Prérequis

- Python 3.11 ou 3.12.
- Godot 4.4.1 (le projet s'ouvre aussi avec Godot 4.7).
- Optionnel : Docker Desktop pour Kafka ; carte NVIDIA et llama.cpp pour les modèles. Sans eux, le jeu tourne avec les règles.

## Lancer

### Avec le jeu (recommandé)

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.lock
godot --path apps/godot
```

Sous Linux ou macOS, remplacer `.venv\Scripts\python` par `.venv/bin/python`. Dans le menu, **Nouvelle simulation** règle la population, la graine, le mode de temps et les décideurs, démarre les serveurs de modèles nécessaires, puis lance elle-même la passerelle Python.

En partie : clic pour inspecter un habitant (mémoire, croyance, raison de sa décision), glisser pour déplacer la vue, molette pour zoomer, F pour suivre, Espace pour la pause, Échap pour le menu. Les cartes en bas de l'écran injectent un événement en direct : rumeur, bulletin, fermeture du marché.

### En ligne de commande

La passerelle accepte les mêmes réglages que le menu. Elle démarre en pause ; Godot s'y connecte sur le port 8765, ou on la démarre à la main.

```powershell
.venv\Scripts\python -B -m backend.api --population 60 --mode sync
```

| Réglage | Option | Exemple |
|---|---|---|
| Nombre d'agents | `--population N` (20 à 120) | `--population 120` |
| Mode d'exécution | `--mode sync` ou `--mode async` | `--mode async` |
| Graine | `--seed N` | `--seed 4207` |
| Un modèle pour une part des habitants | `--llm MODELE --openjev-agents N` | `--llm phi4-mini --openjev-agents 18` |
| Plusieurs modèles (part de la population en %) | `--panel` | `--panel gemma3-1b:30,llama3.2-3b:20` |
| OpenJEV choisit l'action | `--openjev open-jev` (avec `--llm` ou `--panel`, le modèle rédige et OpenJEV décide) | `--llm gemma3-1b --openjev open-jev` |
| Kafka | `--kafka 127.0.0.1:19092` (après `docker compose up -d --wait kafka`) | |
| Enregistrer la partie | `--record results/partie.jsonl` | |

Noms de modèles : `gemma3-1b`, `gemma3-4b`, `llama3.2-3b`, `phi4-mini`, `qwen3-4b` (`configs/models/gpu.yaml`, un serveur llama.cpp par modèle sur les ports 18901 à 18905). Sans option de modèle, les habitants suivent les règles. Pour démarrer une partie sans Godot :

```powershell
curl.exe -X POST -H "Content-Type: application/json" -d '{\"action\":\"pause\"}' http://127.0.0.1:8765/commands
curl.exe http://127.0.0.1:8765/health
```

Run complet à règles sans passerelle (CSV et JSONL dans `results/baseline`) : `.venv\Scripts\python -B -m backend baseline --population 60`.

### Rejouer un run enregistré, sans modèle

Deux runs complets (14 jours, 60 habitants, graine 4207) sont livrés dans `data/replays/` :

| Fichier | Décideurs |
|---|---|
| `Corvale_modeles_4207.jsonl` | 18 habitants confiés à Gemma 3 (6 × 4B, 12 × 1B), 42 aux règles ; 504 décisions de modèle avec leur prompt et leur réponse |
| `Corvale_M10.jsonl` | 60 habitants à règles |

```powershell
.venv\Scripts\python -B -m backend replay
.venv\Scripts\python -B -m backend replay --input data/replays/Corvale_M10.jsonl
```

La commande vérifie le hash de chaque état, l'ordre des événements et le sceau final, puis affiche le résumé du run, sans GPU, sans Kafka et sans réseau. Pour le voir à l'écran : menu **Rejouer une archive** dans le jeu (choisir le fichier dans `data/replays/`), ou `python -B -m backend.api --replay data/replays/Corvale_modeles_4207.jsonl` puis `godot --path apps/godot`.

Installation complète niveau par niveau (Kafka, modèles, embeddings, OpenJEV) : [installation](docs/installation.md), puis `python scripts/verifier_installation.py`.

## Architecture

![Architecture](docs/architecture_complete.svg)

| Document | Contenu |
|---|---|
| [Architecture](docs/architecture.md) | Composants, flux d'une décision jusqu'à l'écran, stockage |
| [Choix techniques](docs/architecture_decisions.md) | Options envisagées, décision retenue, mesures, limite |
| [Contrat d'événements](docs/contrat_evenements.md) | Topics Kafka, schémas (`schemas/`), ordre, reprise |
| [Modèle de temps](docs/modele_temps.md) | Temps simulé, synchrone et asynchrone |
| [Mémoire](docs/memoire_m05.md) | Conception de la recherche dans les souvenirs |
| [Indicateurs](docs/kpis.md) et [protocole](docs/scientific_protocol.md) | Consensus, exactitude, émergence ; hypothèses et graines |
| [Valeur ajoutée des modèles](docs/valeur_ajoutee.md) | Règles, hybride, tout grand ; synchrone et asynchrone |
| [Rapport technique](docs/rapport_technique.md) | Rapport complet |
| [Exigences](docs/tracabilite.md) | Chaque exigence du sujet et sa preuve |
| [Schémas de soutenance](docs/schemas/) | Excalidraw : [blocs](docs/schemas/1_blocs.svg), [flux d'une décision](docs/schemas/2_flux_decision.svg), [maîtriser le projet à deux](docs/schemas/3_maitriser_le_sujet.svg) |

Le corpus fictif est dans [`data/corpus/`](data/corpus/README.md) et le scénario dans `configs/scenarios/corvale.yaml`.

## Contenu du dépôt

| Dossier | Rôle |
|---|---|
| `backend/simulation` | Horloge, épidémie SEIR spatiale, croyances |
| `backend/agents` | Habitants, règles, appels aux modèles, validation des actions |
| `backend/memory` | Souvenirs et recherche |
| `backend/events` | Contrat d'événements, SQLite, publication et lecture Kafka |
| `backend/api` | Passerelle FastAPI : session, WebSocket vers Godot, pont Kafka |
| `apps/godot` | Jeu Godot : menu, ville pixel art, interface |
| `experiments` | Campagnes de mesure et analyses |
| `tests` | Tests automatisés (`python -B -m unittest discover -s tests`) |
| `docs/historique` | Notes et vérifications des jalons précédents |

Tests Godot : `godot --headless --path apps/godot --script res://VerifyJeu.gd -- launch` et `--script res://VerifyPixel.gd -- launch`.
