# FIÈVRE GRISE · Rapport technique et scientifique

Sujet « Mondes vivants », monde n° 06 : *quand une contagion rencontre des choix humains*. Corvale est une ville fictive. Rien dans ce rapport ne décrit une épidémie ou des comportements réels.

---

# Partie I · Rapport technique

## 1. Architecture

```mermaid
flowchart LR
  G[Godot : jeu pixel art] <-->|/stream| API[Passerelle FastAPI]
  API --> SIM[Moteur Python]
  SIM --> MEM[Mémoire SQLite + RAG]
  MEM --> DEC[Règles · OpenJEV · modèles GPU]
  DEC --> V[Validateur]
  V --> SIM
  SIM --> OUT[Outbox] --> K[Kafka] --> C[Consommateur] --> P[Projection]
  P -->|/kpi| G
  SIM --> J[Journal scellé de rejeu]
```

- **Moteur** (`backend/simulation`). SEIR spatial horaire : les contacts naissent de la présence au même lieu, au même pas. Les infections viennent uniquement du moteur, jamais d’un modèle de langage. Les croyances changent par messages reçus, selon la confiance de chaque habitant envers le dispensaire. Toute la part aléatoire passe par un tirage dérivé de la graine : un run se reproduit à l’identique.
- **Décideurs** (`backend/agents`). Trois sources pour l’action d’un habitant : des règles, OpenJEV 2B (modèle de décision qui note les options) et cinq modèles génératifs servis sur GPU par llama.cpp (Gemma 3 1B et 4B, Llama 3.2 3B, Phi-4 mini, Qwen3 4B). Un même contrat `decide(contexte, actions permises)` les sert tous. Dans la configuration retenue pour le jeu, OpenJEV décide de l’action et un modèle génératif local rédige la raison, la croyance, le message et le lieu ([détail](autonomie.md)).
- **Validateur**. Chaque proposition est contrôlée : même habitant, même version du monde, aucune observation postérieure à la décision, action permise et réalisable. Un échec laisse la décision aux règles et est compté. Pour les habitants autonomes, il contrôle aussi la croyance (seulement une cause déjà reçue), le message (texte lu, sortie de rôle) et le lieu.
- **Passerelle** (`backend/api`). Elle fait avancer l’horloge, applique les commandes de Godot, sert l’état par WebSocket et, avec `--kafka`, publie la partie dans Kafka.
- **Visualisation** (`apps/godot`). Jeu pixel art sans joueur : menu, paramètres, ville, habitants animés, inspecteur, courbe, cartes d’injection d’événements, pause, bilan. [Charte pixel](charte_pixel.md).

## 2. Architecture de données

| Donnée | Où | Pourquoi |
|---|---|---|
| Flux d’événements | Kafka, topics `fievre.events`, `fievre.decisions`, `fievre.metrics`, `fievre.invalid` | Gros volume, transport découplé, relecture possible, conservation 7 jours. |
| État courant du monde | Mémoire du processus, capturé en trames | Lu à chaque pas, latence minimale. |
| Mémoire et base de connaissances | SQLite par session : souvenirs datés, FTS5, vecteurs | Accès filtré par habitant et par date, recherche hybride. |
| Historique des runs | SQLite (outbox, projection, journal) et fichiers JSON des campagnes | Requêtes reproductibles entre runs (`experiments/`). |
| Rejeu | Journal JSONL scellé (snapshots, deltas, empreintes) | Relecture sans modèle ni Kafka. |

Chaque type d’événement a un schéma JSON versionné (`schemas/event-v1.json` pour le moteur d’origine, `event-v2.json` pour la partie en direct, avec le texte des messages et les indicateurs d’émergence). Un événement non conforme est mis en quarantaine sans arrêter la simulation. L’outbox transactionnelle garantit qu’un événement n’est publié qu’après son écriture ; la projection ignore les doublons. Après une coupure du broker, les événements publiés mais jamais projetés sont renvoyés (6 004 sur 6 004 projetés après une coupure de 12 s). [Événements](contrat_evenements.md) · [Architecture](architecture.md).

**RAG.** Le corpus fictif (`data/corpus/corvale.json`) contient le bulletin du dispensaire, les consignes d’hygiène, la décision du conseil, la rumeur du puits et le souvenir d’une ancienne épidémie. Chaque habitant a aussi sa mémoire propre : messages reçus avec leur texte, ses décisions et leurs raisons, résumés quotidiens. La recherche filtre d’abord par propriétaire et par date, puis combine plein texte, vecteur de concepts propre à Corvale et, en option, embeddings BGE-M3 sur GPU. [Mémoire](memoire_m05.md).

## 3. Modèle de temps

Une horloge simulée explicite avance d’une heure par pas. Chaque événement porte son moment simulé et son moment de traitement. Deux modes, choisis au lancement :

- **Synchrone** : le monde attend toutes les décisions du pas.
- **Asynchrone** : les demandes partent à l’heure de décision, le monde continue, et chaque réponse s’applique au pas où elle arrive, avec son retard mesuré. L’information utilisée reste celle du pas de la demande : aucune violation temporelle, l’habitant agit simplement en retard. [Temps](modele_temps.md).

## 4. Contraintes des modèles gratuits

Tous les modèles sont locaux, gratuits et utilisés tels quels. Sur la carte RTX 5060 (8 Go), un modèle génératif décide en 0,17 à 0,35 s ; OpenJEV en 0,5 à 1,4 s. La mémoire vidéo ne permet pas de charger tous les modèles ensemble : la passerelle sert un modèle par décideur, en file. Chaque appel est borné (contexte 2 048 tokens, 32 tokens de sortie pour une action, 220 avec raison et message, 8 à 20 s de délai) et tracé (prompt, réponse brute, tokens, latence, statut). Une réponse absente, invalide ou hors rôle laisse la décision aux règles. [Modèles sur GPU](modeles_gpu.md).

## 5. Articulation simulation, Kafka et Godot

Avec l’option **Flux Kafka**, chaque événement de la partie suit la chaîne simulation → outbox → Kafka → consommateur → projection → `/kpi` → Godot, et la barre d’état affiche les indicateurs relus depuis la projection avec le décalage mesuré. À 40 habitants, ce décalage médian vaut 42 ms ; à 120, le consommateur devient le facteur limitant (médiane 1,2 s, maximum 9 s). La carte et l’état des habitants passent par le flux direct `/stream`. [Charge](historique/charge_m13.md).

---

# Partie II · Mini-article scientifique

## Question

Un récit commun sur la cause de la fièvre apparaît-il assez tôt dans la ville, et que change le fait de confier une partie des habitants à des modèles de langage qui décident, se souviennent et se parlent ?

## Définition et indicateur

Le contexte commun est le récit partagé (cause, gravité, geste). L’indicateur d’émergence E vaut 1 si un même récit est dominant, à au moins 70 % de la ville et 60 % de chaque quartier, sur trois clôtures consécutives avant J7, et relié à des transmissions entre habitants. [Définitions](kpis.md).

## Protocole

Cinq graines (4207, 7301, 16033, 26171, 58757), 60 habitants, 14 jours. Comparaison à une baseline à règles soumise aux mêmes scénarios. Hypothèses, critères et seuils fixés et committés avant chaque collecte. Aucun test de significativité : un effet est dit observé s’il atteint son seuil dans la même direction pour au moins quatre graines sur cinq. Toutes les valeurs par graine sont publiées. [Protocole M00](scientific_protocol.md) · [Plan de conformité](historique/plan_conformite.md).

## Résultats

| Contraste | Résultat | Selon le critère fixé |
|---|---|---|
| L’indicateur distingue l’émergence (B3) | E = 1 dans 5 runs sur 5 de la ville confiante (J6), E = 0 dans 5 runs sur 5 de la ville divisée | **Rempli** |
| Règles contre hybride Gemma 1B/4B (H3, scénario d’origine) | Consensus identique (31,67 %), infections 47,8 → 40,2 | Non soutenue |
| Messages en langage naturel (A2) | 200 à 243 messages par run, 86 % fidèles, 2 à 6 changements de croyance après un message, exactitude 0,50 → 0,61, consensus −0,024 à −0,062 | Critère principal **rempli** ; effet sur le consensus non observé |
| Autonomie (raison, croyance, alerte, lieu), scénario d’origine | Consensus +0,038, exactitude +0,17, infections inchangées | Non observé |
| Synchrone contre asynchrone (C5) | Retard 5,6 à 7 h, décisions −20 %, infections 0, 0, +10, +8, +6 | Retard confirmé ; infections non rempli |
| Sobriété, hybride contre tout grand (E5) | Appels et tokens −70 %, durée −76 %, consensus identique, infections −20, 0, −5, 0, 0 | Consensus rempli ; infections non rempli |
| Retrieval retiré (H4) | Aucun effet sur les retournements de récit ni la couverture | Non soutenue |
| Bulletin précoce (H1) | Aucun effet dans la fenêtre étudiée | Non soutenue |

![Infections selon les décideurs](figures/infections_decideurs.svg)

![Coût selon le nombre et la taille des modèles](figures/cout_modeles.svg)

Synthèse et tableaux complets : [valeur ajoutée des modèles](valeur_ajoutee.md).

Dispersion : sous règles dans la ville divisée, consensus J1–J7 0,407 (écart-type 0,022) et infections 36 à 59. [Résultats de conformité](resultats_conformite.md) · [Autonomie](experiment_autonomie.md) · [M12](resultats_m12.md).

## Discussion

- **Ce que le LLM apporte, mesuré.** Dans cette ville, confier des habitants à un modèle ne fait pas émerger de récit commun ; c’est la confiance envers le dispensaire, quartier par quartier, qui décide de l’émergence. Les modèles font baisser les contacts (environ −13 à −16 %) parce qu’ils choisissent plus souvent une précaution, et, quand ils peuvent changer de croyance, ils adoptent plus souvent la cause exacte. Leurs messages, parfois déformés ou vagues, fragmentent le récit au lieu de le renforcer.
- **Réponse à Q1 du jury.** En remplaçant les agents LLM par la baseline, on perdrait la baisse des contacts, la hausse de l’exactitude, les raisons et les messages visibles dans l’inspecteur ; la courbe de consensus et l’indicateur d’émergence resteraient presque identiques.
- **Réponse à Q2.** L’indicateur sépare deux villes peuplées des mêmes agents à règles selon la seule confiance du quartier bas : il mesure la diffusion du récit dans les deux quartiers, pas la ressemblance des réponses d’un modèle.
- **Artefacts possibles.** Gemma 3 4B choisit une précaution pour tous les habitants à chaque décision (précautions 1,00) : une partie de « l’apport » du grand modèle reflète une posture prudente apprise, pas un raisonnement situé. Aucune sortie de rôle explicite n’a été détectée sur environ 3 600 textes, mais le détecteur ne voit que des formulations explicites.

## Limites

Monde fictif, 60 habitants, une seule ville, cinq graines par configuration. Le corpus compte cinq documents ; l’évaluation du retrieval porte sur seize requêtes. Les scénarios contrastés et la diffusion aléatoire ont été réglés sur des graines hors campagne. Un seul modèle génératif (Phi-4 mini) pour l’autonomie et les messages. La campagne OpenJEV porte sur 18 habitants et cinq graines (bras O et J, rédacteur de 1 milliard de paramètres) ; la taille de modèle à grande échelle n’a pas été étudiée. L’énergie du GPU n’est mesurée que sur des runs de 2 jours (une graine, GPU seul) : hybride 0,31 Wh contre 1,53 Wh pour tous les habitants confiés au grand modèle ; les runs de 14 jours ne sont pas mesurés.

---

# Partie III · Bilan de sobriété

| Configuration (60 habitants, 14 jours) | Appels | Tokens | Durée | Ce qu’elle apporte par rapport aux règles |
|---|---|---|---|---|
| Règles | 0 | 0 | 7 à 18 s | Référence |
| Phi-4 mini, 18 habitants, action seule | 504 | 105 000 | 122 s | Contacts −13 %, infections −4 en médiane |
| Phi-4 mini, 18 habitants, autonome et messages | 504 | 289 000 | 589 s | Exactitude +0,11, consensus −0,04, infections +1 en médiane |
| Hybride Gemma 4B/1B, 18 habitants | 504 | 115 000 | 138 s | Infections −5 en médiane |
| Gemma 4B pour les 60 habitants | 1 680 | 380 000 | 572 s | Précautions systématiques |
| Phi-4 mini en asynchrone | 389 à 424 | 84 000 | 109 s | Décisions en retard de 6 h en moyenne |

L’hybride économise 70 % des appels et des tokens par rapport au grand modèle partout sans changer le récit commun ; il ne reproduit pas la baisse d’infections du grand modèle dans deux graines sur cinq. L’autonomie coûte 2,8 fois plus de tokens et 4,8 fois plus de temps que la décision d’action seule, pour un gain d’exactitude mais aucun gain de consensus. Les estimations énergétiques CodeCarbon (pilotes, hypothèse de réseau marocain à 630 gCO₂eq/kWh) figurent dans le [bilan M11](sobriete_m11.md) ; les campagnes GPU n’ont pas été instrumentées.
