> Ancien README, organisé par jalons (M00 à M14). Conservé pour l'historique ; le README à jour est à la racine du dépôt. La vue 3D et la vue analytique 2D qu'il mentionne ont été retirées le 16 décembre 2026.

# FIÈVRE GRISE

FIÈVRE GRISE est une simulation fictive de diffusion d'informations et d'épidémie à Corvale. Le moteur Python simule des habitants et un modèle SEIR spatial. Godot affiche la ville et les indicateurs. Deux modèles Gemma locaux peuvent proposer des actions, qui passent par un validateur. SQLite conserve les traces et Kafka transporte les événements de la baseline instrumentée.

Le projet reste en cours de qualification. Les comparaisons M12 synchrones sont disponibles sur cinq graines, ainsi que les mesures de charge M13. La comparaison asynchrone complète et une répétition interactive restent à mener. OpenJEV dispose d'un adaptateur expérimental et n'est pas activé dans le pilote.

Les mesures locales documentées ont été réalisées sous Windows 11 avec un Intel Core i5-13400F, environ 32 Go de RAM et une RTX 5060. Les modèles GGUF ont été exécutés sur CPU. Les temps varient avec le matériel et les autres activités.

## Jouer à Corvale en 3D

`godot --path apps/godot` ouvre le jeu : une simulation en 3D sans joueur, avec menu principal, paramètres, partie, menu pause et bilan de fin. **Nouvelle simulation** règle la population (20 à 120), la graine, le mode synchrone ou asynchrone, les modèles Gemma locaux et l'enregistrement d'un journal, puis lance elle-même la passerelle Python. Le choix **Qui décide pour les habitants** confie 30 % ou la totalité de la population à OpenJEV 2B ou à l'un des cinq modèles génératifs servis sur le GPU (Gemma 3 1B et 4B, Llama 3.2 3B, Phi-4 mini, Qwen3 4B), que le jeu démarre lui-même. Comparaison des modèles : [modèles sur GPU](../modeles_gpu.md). Les habitants confiés à un modèle génératif expliquent leur décision, la mémorisent, peuvent changer de croyance, prévenir un proche et choisir un lieu, sous le contrôle du moteur : [autonomie](../autonomie.md). **Rejouer une archive** lit un journal scellé, par exemple `Corvale_M10.jsonl`, sans modèle ni Kafka.

Le jeu cherche Python dans `.venv` à la racine du projet. Sinon, régler l'interpréteur et le dossier du projet dans **Paramètres › Simulation**, ou définir `FIEVRE_PYTHON` et `FIEVRE_PROJET`. En partie : clic gauche pour inspecter un habitant, clic droit pour tourner, molette pour zoomer, ZQSD ou flèches pour se déplacer, F pour suivre l'habitant choisi, C pour la caméra cinématique, H pour masquer l'interface, Espace pour la pause et Échap pour le menu. Détails et vérification : [le jeu 3D](jeu_3d.md). Installation sur une autre machine, niveau par niveau : [installation](../installation.md) et `python scripts/verifier_installation.py`.

## Utilisation et résultats

- [Démarrer la visualisation Godot](visualisation_m04.md) et [utiliser les modèles locaux](../modeles_m06.md).
- [Rejouer une archive sans service d'inférence](../rejeu_m10.md).
- [Réponses aux questions du jury](../questions_jury.md).
- [Consulter le protocole et les KPI](../scientific_protocol.md), [la campagne hybride](../experiment_hybrid_m12.md) et [les coûts estimés](../sobriete_m11.md).
- [Comprendre les composants et les flux](../architecture.md) et [suivre les tâches restantes](../../Fievre_Grise_Milestones_Roadmap.md).
- [Lire le rapport technique et scientifique](../rapport_technique.md) et [la matrice des exigences](../tracabilite.md).
- [Préparer une démonstration et son secours](../demo_soutenance.md).

Pour changer la population de la baseline console, employer `--population` avec la commande ci-dessous. La passerelle lit `configs/runs/baseline.yaml`. Le mode `sync` ou `async` se règle dans ce fichier pour le pilote à modèles locaux. La campagne hybride complète possède son propre lanceur décrit dans le rapport M12.

## Démarrage M01

Le test de démarrage requiert Git et Python 3.11 ou 3.12. Le fichier `Fievre_Grise_M01_M02.bundle` contient le dépôt local à cloner.

```powershell
git clone -b main "C:\chemin\Fievre_Grise_M01_M02.bundle" fievre-grise
cd fievre-grise
python -m venv .venv
$py = '.\.venv\Scripts\python.exe'
& $py -m pip install -r requirements.lock
& $py -m ruff check backend tests
& $py -m ruff format --check backend tests
& $py -B -m unittest discover -s tests -v
& $py -B -m backend smoke --config configs/runs/smoke.yaml
```

Sous Linux/macOS, utiliser `.venv/bin/python` ou `make setup` et `make test`. Le test de démarrage charge et valide Corvale, avance l'horloge d'un pas et émet un objet JSON avec `status: ok`, `tick: 1`, `active_agents: 0` et `llm_calls: 0`. `make replay` et `make experiments` indiquent les jalons M10 et M12.

Le projet Godot cible **4.4.1 stable** (`apps/godot/.godot-version`). Avec le binaire officiel sur le PATH, `godot --headless --path apps/godot --quit-after 120 -- --smoke` ouvre la scène et affiche `FIEVRE_GRISE_GODOT_OK`. [Version Godot](https://godotengine.org/download/archive/4.4.1-stable/).

Pour le développement Kafka, démarrer Docker Desktop, puis lancer `make dev` ou `docker compose up -d --wait kafka`. Le port hôte par défaut est `127.0.0.1:19092`. `docker compose down` arrête le projet et conserve son volume. Le [guide Apache Kafka](https://kafka.apache.org/quickstart/) décrit le broker utilisé.

Pour l'inférence locale, les noms `gemma3:1b` et `gemma3:4b`, l'adresse et le stockage sont définis dans `configs/models/ollama.yaml`. Copier les valeurs souhaitées de `.env.example` dans l'environnement du terminal. Définir `OLLAMA_MODELS` avant de démarrer Ollama. Avec un dossier de stockage neuf, extraire les deux archives fournies dans ce dossier pour retrouver leurs répertoires `blobs` et `manifests`, puis lancer `ollama serve`. Dans un deuxième terminal, `python -m backend models` avec l'environnement Python du projet vérifie les deux noms et les tailles annoncées par le serveur. [Configuration d'Ollama sous Windows](https://docs.ollama.com/windows) · [Inventaire des modèles](https://docs.ollama.com/api/tags).

Les mesures sur les Gemma 3 locaux sont documentées dans [le relevé matériel](mesures_m00/README.md). Le [suivi des tickets](contributing.md) décrit les branches et conventions de contribution.

## Baseline M02

Depuis la racine et avec l'environnement Python ci-dessus, lancer la baseline à règles dans un nouveau dossier de sortie. `make run` lance la configuration SEIR par défaut.

```powershell
& $py -B -m backend baseline --population 60 --resident ouvrier_quartier_haut_01 --output results/seir-60
& $py -B -m backend baseline --population 60 --model sir_constant --output results/sir-60
```

Chaque commande écrit `courbe.csv`, `trajectoire.csv`, `evenements.jsonl` et `resume.json`. `--config` permet de choisir un autre fichier YAML avec sa propre graine. La simulation à règles est autonome et utilise une horloge simulée d'une heure par pas. Les mesures de qualification et les limites de la baseline figurent dans [le rapport M01–M02](verification_m01_m02.md).

## Flux Kafka M03

La baseline peut conserver ses événements dans SQLite avec `--database`. Un publieur séparé les envoie dans Kafka et un consommateur les valide avant de mettre à jour sa projection. Le guide décrit les commandes, les schémas et le test de coupure du broker. [Guide des événements et de la reprise](../contrat_evenements.md).

## Carte et visualisation M04

La vue analytique 2D d'origine reste disponible : lancer `python -B -m backend.api` dans l'environnement du projet puis `godot --path apps/godot res://Main.tscn` dans un autre terminal. Le bouton **Démarrer** lance l'horloge. Les commandes, la lecture d'un enregistrement et le test de reconnexion sont décrits dans [le guide Godot de Corvale](visualisation_m04.md).

## Mémoire et recherche M05

L'inspecteur affiche les réceptions et synthèses datées. Le serveur garde ces données dans `results/memory.sqlite3`. [Fonctionnement et évaluation de la mémoire](../memoire_m05.md).

## Deux modèles locaux M06

Le pilote en console déclenche un échange entre deux habitants équipés de Gemma 3 1B et 4B. [Commande, paramètres et limites du pilote](../modeles_m06.md).

## Validation des actions M07

Le moteur vérifie les propositions hybrides avant de les appliquer. OpenJEV reste désactivé dans le pilote. [Contrat, traces et état de qualification](../actions_m07.md).

## Bilan M00

**13 novembre 2026 — M00 : 14 tâches validées sur 14.** Les six hypothèses ont chacune une variation indépendante, une mesure, un témoin et une règle de comparaison. Un exemple et un contre-exemple d'émergence sont vérifiés sur des données artificielles. Le budget de temps initial est désormais fondé sur un pilote local avec deux tailles de Gemma 3.

| Livrable | Contenu |
|---|---|
| [Roadmap mise à jour](../../Fievre_Grise_Milestones_Roadmap.md) | Copie de la roadmap d'origine ; 14 cases M00 cochées. Toutes les autres sections conservent leur état. |
| [Exigences](../requirements.md) | 32 exigences officielles A1–F6, niveaux et preuves attendues, à partir de la fiche lue. |
| [Protocole scientifique v1.0.1](../scientific_protocol.md) | Contrôles et critères H1–H6 ; SIR mécanique et référence SEIR spatiale ; temps, graines et enveloppe. |
| [KPI v1.0.0](../kpis.md) | Consensus, exactitude et comportements séparés ; seuils préétablis et cas contrastés. |
| [Corvale](../../configs/scenarios/corvale.yaml) et [matrice M00](../../configs/scenarios/matrice_m00.yaml) | 60 habitants ; 5 seeds appariés pour 10 runs prévus sur A/B. Les fichiers YAML 1.2 utilisent la syntaxe JSON pour être lus sans dépendance. |
| [Relevés et méthode](mesures_m00/README.md) | Pilote sur le PC cible ; mesures brutes, versions, limites et commandes de vérification. |

### Vérifications effectuées

Cinq tests : couverture des 32 exigences sans doublon ; cohérence des effectifs, lieux et références ; intégrité des six contrastes et des plafonds d'appels/tokens ; calcul du plafond de temps depuis les relevés bruts ; exemples d'émergence et de non-émergence. Dans le cas artificiel, le récit partagé peut être faux et l'indicateur se déclenche à J5 ; il ne se déclenche pas quand la même convergence arrive trop tard, sans relais ou dans un seul quartier. Ce sont des contrôles du cadrage, avec un oracle réduit à un récit ; ils ne valident pas le futur moteur ni l'indicateur complet en direct.

Rejouer les vérifications à la racine de ce dossier avec Python 3.11 ou plus récent :

```text
python -B -m unittest discover -s tests -v
```

### Budget et suite

L'enveloppe par run hybride est de **504 tentatives**, **580 608 tokens** et **2 h 15 sur la configuration CPU mesurée**. Le pilote comprend 74 appels locaux Gemma 3 et trois mesures de temps à règles avec le moteur historique. Revalider la durée sur le moteur intégré avant la campagne : les frais réels de Kafka, Godot, RAG, NetworkX et CodeCarbon ne sont pas couverts par le pilote.

Ce bilan décrit l'état au terme de M00. Les campagnes et qualifications ultérieures sont référencées au début de ce document.
