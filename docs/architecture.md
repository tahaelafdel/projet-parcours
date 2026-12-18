# Architecture de FIÈVRE GRISE

Corvale est une simulation fictive. Les probabilités du modèle SEIR et les comportements représentent des règles de jeu, sans calibration pour des décisions sanitaires réelles.

Architecture complète du jeu (novembre 2026, scénario étendu et panel de modèles compris) : [architecture_complete.excalidraw](architecture_complete.excalidraw), aperçu [architecture_complete.svg](architecture_complete.svg). Premier schéma : [architecture.excalidraw](architecture.excalidraw) (aperçu : [architecture.svg](architecture.svg)).

```mermaid
flowchart LR
  G[Godot : jeu pixel art] <-->|/stream : état et carte| API[Passerelle FastAPI]
  G -->|commandes| API
  API --> SIM[Moteur de simulation]
  SIM --> MEM[Mémoire SQLite : FTS5, concepts, BGE-M3 optionnel]
  MEM --> DEC[Décideurs : règles, OpenJEV, modèles GPU llama.cpp]
  DEC --> VALID[Validateur : temps, version du monde, actions, croyances reçues]
  VALID --> SIM
  SIM --> GRAPH[Graphes NetworkX et indicateurs]
  SIM --> JOURNAL[Journal de rejeu scellé]
  SIM --> OUTBOX[Outbox SQLite]
  OUTBOX --> KAFKA[Kafka : events, decisions, metrics]
  KAFKA --> CONS[Consommateur]
  CONS --> PROJ[Projection SQLite]
  PROJ -->|/kpi : indicateurs| G
  PROJ -.->|réconciliation| OUTBOX
```

Avec l’option `--kafka` (« Flux Kafka » dans le jeu), la partie en direct publie tous ses événements dans Kafka et la barre d’état de Godot affiche les indicateurs relus depuis la projection. L’état des habitants et la carte arrivent par le flux direct `/stream`. Après une coupure du broker, la publication reprend, le consommateur est recréé, et les événements publiés mais jamais projetés sont renvoyés depuis l’outbox ; la projection ignore les doublons. Sans l’option, la passerelle fonctionne sans Kafka. Le rejeu lit les snapshots et deltas enregistrés, vérifie leur hash et les transmet à Godot par le même protocole.

## Scénario étendu et panel de modèles

Le scénario « Corvale étendu » ajoute des actions (se faire tester, acheter un masque, garder ses distances, rentrer chez soi, aider un voisin, faire des courses), deux lieux et deux interventions ; plusieurs modèles génératifs y commandent chacun une part de la population, et OpenJEV, partagé, choisit l'action finale à partir du texte rédigé et de la mémoire. Détail et mesures : [actions étendues](actions_etendues.md).

## Données et provenance

SQLite conserve les souvenirs par agent et leurs dates, les événements de graphe, les décisions et la projection. Le stockage événementiel utilise une outbox transactionnelle. Le consommateur déduplique les messages et place les entrées invalides en quarantaine. La recherche mémoire filtre les informations futures avant de construire le contexte. Les empreintes du code, de la configuration et du corpus figurent dans les journaux de campagne. Les modèles sont identifiés par leur nom et le SHA-256 de leurs poids.

La recherche combine FTS5 avec des vecteurs creux normalisés produits par le lexique déterministe `corvale-concepts-v1` et, quand un serveur d’embeddings est actif, avec les vecteurs BGE-M3 mis en cache par souvenir ([détail](memoire_m05.md)). Les vecteurs sont conservés en JSON dans SQLite. Leur couverture dépend du vocabulaire du scénario. Les snapshots d'état sont enregistrés régulièrement dans le stockage événementiel. Le journal de présentation commence par un snapshot, puis conserve les deltas et un sceau final.

La simulation à règles et le pilote Gemma ont des points d'entrée distincts. Une proposition LLM est validée selon l'agent, l'instant, la version du monde et les actions permises. En cas d'échec, le moteur conserve son comportement à règles et enregistre l'incident. OpenJEV dispose d'une interface expérimentale dont la qualification est ouverte.

## Séquence d'une décision hybride

```mermaid
sequenceDiagram
  participant S as Simulation
  participant M as Mémoire
  participant L as Modèle local
  participant V as Validateur
  S->>M: Chercher les souvenirs visibles au pas courant
  M-->>S: Résultats datés et contexte
  S->>L: Demande structurée et actions autorisées
  L-->>S: Proposition ou erreur
  S->>V: Vérifier agent, temps et action
  V-->>S: Accepter ou utiliser les règles
  S->>S: Enregistrer décision, événements et indicateurs
```

## États de santé

```mermaid
stateDiagram-v2
  [*] --> S
  S --> E: exposition simulée
  E --> I: fin de l'incubation
  I --> R: fin de la période infectieuse
```

## Utilisation

```mermaid
flowchart LR
  U[Utilisateur] --> START[Démarrer ou mettre en pause]
  U --> INSPECT[Inspecter un habitant]
  U --> INJECT[Injecter bulletin ou rumeur]
  U --> VIEW[Consulter carte et indicateurs]
  U --> REPLAY[Rejouer une archive]
  REPLAY --> CHECK[Vérifier les hashes]
```

## Classes principales

```mermaid
classDiagram
  class Scenario
  class Baseline {
    +step()
    +curve_point()
  }
  class Live {
    +update()
    +command()
  }
  class Replay
  class Scheduler {
    +collect()
    +close()
  }
  class MemoryRepository {
    +search()
  }
  class Journal {
    +append()
  }
  Scenario --> Baseline
  Live --> Baseline
  Live --> MemoryRepository
  Live --> Journal
  Scheduler --> Baseline : propositions validées
```

## Rejeu

```mermaid
sequenceDiagram
  participant G as Godot
  participant A as Passerelle
  participant R as Replay
  participant J as Archive
  A->>R: Ouvrir l'archive
  R->>J: Lire snapshot et deltas
  R->>R: Vérifier révisions, hashes et sceau
  G->>A: Connexion WebSocket
  A-->>G: Snapshot puis deltas de présentation
```

## Déploiement local

```mermaid
flowchart TB
  subgraph PC[Poste local]
    godot[Godot 4.4.1]
    python[Python et FastAPI]
    db[(SQLite et archives)]
    gemma[Serveurs Gemma sur CPU]
    docker[Docker et Kafka]
  end
  godot <-->|127.0.0.1:8765| python
  python <--> db
  python <-->|ports 18891 et 18892| gemma
  python <-->|127.0.0.1:19092| docker
```

Les indicateurs et leurs limites sont détaillés dans [KPI](kpis.md). Les événements et la reprise Kafka sont décrits dans [le guide M03](contrat_evenements.md). La comparaison des coûts et les limites de CodeCarbon figurent dans [M11](sobriete_m11.md).
