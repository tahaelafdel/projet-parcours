# FIÈVRE GRISE — Roadmap d'exécution et jalons de livraison

**Projet :** Mondes Vivants, 5A IA & Big Data — EIGSI Casablanca  
**Périmètre :** simulation multi-agents d'une épidémie fictive à Corvale  
**Équipe cible :** binôme | **Durée cible :** 8 semaines  
**Statut :** plan proposé, à ajuster après benchmark matériel  
**Version du plan :** 1.0 — 12 novembre 2026

> **But final :** démontrer, sur plusieurs expériences reproductibles, comment les croyances et la circulation de l'information modifient les comportements, les contacts et, indirectement, la dynamique d'une épidémie simulée. Le moteur épidémiologique reste déterministe/stochastique contrôlé ; les LLM décident des comportements sociaux, **jamais** directement du fait qu'une infection survient.

## 0. Principes et critères incontournables

### 0.1 Exigences issues du sujet « Mondes Vivants »

- **Kafka** transporte les événements de la simulation ; leur granularité est justifiée.
- **Godot** visualise en direct la ville, les agents, l'état de l'épidémie et les indicateurs.
- **LLM gratuits** (locaux ou API) ; **ce projet choisit au moins deux modèles génératifs locaux de tailles différentes**, affectés aux agents selon leur rôle et leur expérience. Un modèle de classification OpenJEV **ne remplace pas** cette exigence.
- Des **agents à règles** cohabitent avec les agents LLM, avec allocation explicite et justifiée.
- **RAG obligatoire**, avec évaluation documentée de la pertinence des informations récupérées.
- Population paramétrable **au lancement**, sans modification du code.
- Exécution **synchrone** et **asynchrone**, horloge simulée et timestamps de traitement distincts ; contrôle des incohérences temporelles.
- Mémoire propre par agent, dialogue en langage naturel et inspection d'un agent en direct.
- Injection d'un événement par l'interface et observation de ses conséquences.
- **Baseline sans LLM**, **au moins 5 runs par configuration et 2 configurations**, dispersion présentée et discutée.
- **Rejeu strict** d'un run enregistré **sans appel LLM** (visualisation et indicateurs reproduits).
- Traçabilité des schémas d'événements, détection et isolement des messages invalides.
- Mesure des appels, tokens, latences, temps de calcul et de l'énergie lorsque mesurable ; comparaison coût/apport.
- Corpus **fictif et neutre** ; résultats d'un modèle expérimental, pas prédictions sanitaires réelles.

### 0.2 Définition de « terminé » pour le projet

Un rendu est **terminé** uniquement si le jury peut :

1. Installer et démarrer le système sur une autre machine en suivant le `README`.
2. Choisir une population, un scénario, un seed, le mode temporel et les modèles **sans toucher au code**.
3. Observer en direct Corvale sous Godot et voir évoluer les courbes de santé **et** de croyances.
4. Cliquer sur un habitant et voir ses souvenirs accessibles, croyances, sources et dernière décision justifiée.
5. Injecter une rumeur ou un bulletin officiel ; constater la propagation de l'information puis les changements éventuels de contacts.
6. Exécuter des agents à règles, des agents utilisant le **petit LLM local** et des agents utilisant le **grand LLM local**.
7. Lancer un run en mode synchrone et un autre en asynchrone ; expliquer les différences et les retards.
8. Rejouer une exécution enregistrée **sans aucun service d'inférence actif**, avec les mêmes événements et indicateurs.
9. Montrer un protocole scientifique préétabli, des répétitions, la baseline et une analyse honnête des résultats.
10. Présenter les coûts d'inférence et une estimation énergétique/carbone avec ses limites.

### 0.3 Priorisation

- **P0 — indispensable :** toutes les exigences « socle », baseline, visualisation, Kafka, mémoire/RAG, 2 modes, 2 LLM locaux, tests, replay et mesures.
- **P1 — qualité attendue :** comparaison de profils, robustesse face aux erreurs LLM, comparaison des modes, évaluation approfondie du RAG, graphes et optimisation hybride.
- **P2 — excellence / sous réserve du temps :** visualisation des chaînes causales, étude sous charge, deux tailles de population en démonstration, graphes interactifs et extensions de mémoire.
- **OpenJEV :** composant d'optimisation candidat, à conserver seulement si son intégration et son benchmark apportent une valeur mesurable.
- **Graphify :** outil éventuel d'analyse du code/documentation ; **pas** une dépendance requise de la mémoire des agents. Le graphe social runtime est géré par NetworkX.

---

## 1. Vue d'ensemble des jalons

| ID | Semaine cible | Jalon | Pré-requis | Preuve de sortie |
|---|---|---|---|---|
| **M00** | S1 | Cadrage scientifique et critères | — | Hypothèses, KPI, protocole versionné |
| **M01** | S1 | Repository, environnements et CI | — | Installation reproductible et tests initiaux |
| **M02** | S1–S2 | Monde Corvale et baseline épidémiologique | M00, M01 | Run SIR/SEIR sans IA, contrôlable par seed |
| **M03** | S2–S3 | Event sourcing, Kafka et stockage | M02 | Flux validé + journal + outbox + snapshots |
| **M04** | S2–S3 | Godot + FastAPI en temps réel | M02, M03 | Carte, agents, courbes et injection |
| **M05** | S3–S4 | Mémoire, RAG et provenance | M03 | Retrieval pertinent, personnel et temporel |
| **M06** | S4 | 2+ LLM génératifs locaux + dialogue | M05 | Deux tailles en service, conversations causales |
| **M07** | S4–S5 | Orchestration hybride + OpenJEV | M06 | Décisions valides, fallback, benchmark |
| **M08** | S5–S6 | Modes synchrones/asynchrones | M03, M07 | Stale decisions testées, latences tracées |
| **M09** | S5–S6 | Réseaux, indicateurs d'émergence | M04, M05 | Deux graphes + KPI live explicables |
| **M10** | S6 | Rejeu strict et résilience | M03–M09 | Replay hors ligne équivalent au run original |
| **M11** | S6–S7 | Mesure d'énergie, carbone et coût | M06, M07 | Coût/run et comparaison d'efficience |
| **M12** | S7 | Campagne expérimentale | M00, M10, M11 | Jeux de résultats répétés et analysables |
| **M13** | S7–S8 | Tests de charge et optimisation | M10–M12 | Benchmark, mesures et limites documentées |
| **M14** | S8 | Rapport, soutenance, livraison | Tous P0 | Démo intégrale + rapport + dépôt figé |

```mermaid
flowchart LR
  M00["M00 Cadrage"] --> M02["M02 Baseline"]
  M01["M01 Environnements"] --> M02
  M02 --> M03["M03 Kafka / données"]
  M03 --> M04["M04 Godot / API"]
  M03 --> M05["M05 Mémoire / RAG"]
  M05 --> M06["M06 Deux LLM locaux"]
  M06 --> M07["M07 Hybride / OpenJEV"]
  M03 --> M08["M08 Temps"]
  M07 --> M08
  M04 --> M09["M09 Graphes / KPI"]
  M05 --> M09
  M08 --> M10["M10 Replay / résilience"]
  M09 --> M10
  M07 --> M11["M11 Coût / carbone"]
  M10 --> M12["M12 Expériences"]
  M11 --> M12
  M12 --> M13["M13 Optimisation"]
  M13 --> M14["M14 Livraison"]
```

> **Interprétation :** dépendances logiques, pas un ordonnancement strictement séquentiel. Développer Godot et la mémoire en parallèle, mais les faire consommer le même contrat d'événements.

---

## M00 — Cadrage scientifique, scénarios et observabilité (S1)

**Objectif :** figer les questions à tester **avant** d'observer les premiers résultats.

### Tâches

- [x] Lire la fiche FIÈVRE GRISE et lister les exigences A1–F6 dans `docs/requirements.md`.
- [x] Définir le scénario Corvale : marché, école, atelier, dispensaire, quartiers, puits, conseil municipal.
- [x] Définir profils et relations initiales : soignante, commerçants, parents, sceptique, habitants vulnérables, voisins.
- [x] Définir un **pathogène fictif** et ses paramètres : probabilité de transmission, incubation, durée d'infection, gravité. Ne pas le présenter comme maladie réelle.
- [x] Définir le modèle minimal **SIR** et le modèle spatial **SEIR** ; choisir lequel sert de référence.
- [x] Définir les croyances : `cause_presumee`, `gravite_percue`, `confiance_dispensaire`, `intention_precaution`.
- [x] Séparer les trois notions : consensus sur une croyance, exactitude de la croyance, comportement observé.
- [x] Choisir **un indicateur d'émergence principal**, son équation, son seuil/critère (préenregistré) et ses cas de non-émergence.
- [x] Définir les KPI secondaires : infections cumulées, pic infectieux, nombre de contacts, décisions d'isolement, délai information→comportement, divergences entre quartiers.
- [x] Énoncer les hypothèses (voir section 8) et les expériences qui peuvent les infirmer.
- [x] Définir l'horizon de simulation (p. ex. 14 jours simulés), le grain de temps et les conditions d'arrêt.
- [x] Définir la structure d'un seed global et de sous-seeds (maladie, contacts, comportements, échantillonnage des décisions).
- [x] Concevoir un plan de simulation permettant au moins 5 runs par configuration et au moins 2 configurations.
- [x] Fixer une enveloppe initiale en appels/tokens/temps ; **ajuster à partir des mesures**, non d'estimations arbitraires.

**Livrables :** `docs/scientific_protocol.md`, `configs/scenarios/*.yaml`, `docs/kpis.md`, `docs/requirements.md`.  
**Critère de passage :** chaque hypothèse possède une manipulation indépendante, une mesure, une baseline et une règle de comparaison. Un exemple d'émergence et un contre-exemple existent.

---

## M01 — Socle logiciel et reproductibilité du développement (S1)

**Objectif :** rendre le projet exploitable par les deux membres et vérifiable de bout en bout.

### Tâches

- [x] Créer un dépôt Git avec branches, conventions de commits et suivi d'issues (`M00`–`M14`).
- [x] Initialiser Python 3.11+ avec dépendances verrouillées (`uv.lock` ou équivalent).
- [x] Initialiser le projet Godot 4, version épinglée et scène `Main.tscn`.
- [x] Mettre en place `docker compose` pour Kafka et services nécessaires. Godot peut rester une application native.
- [x] Prévoir Ollama et **2 modèles locaux distincts**, configurés via noms et chemins, sans hardcode dans le code.
- [x] Écrire les commandes reproductibles : `make setup`, `make test`, `make dev`, `make run`, `make replay`, `make experiments` (cibles à implémenter progressivement).
- [x] Ajouter formatage, lint, tests unitaires, types Python, et CI légère.
- [x] Isoler tous les accès externes par interfaces : `LLMProvider`, `DecisionProvider`, `MemoryRepository`, `EventBus`, `Clock`.
- [x] Définir une configuration YAML validée (population, rôles, modèles, seed, mode, scénario, paramètres épidémiologiques).
- [x] Documenter matériel testé, mémoire disponible, CPU/GPU et limites d'inférence.

**Livrables :** dépôt initial, `compose.yaml`, `.env.example`, configs versionnées, tests CI.  
**Critère de passage :** un membre clone le dépôt et exécute les tests puis une simulation « vide » en suivant uniquement le README.

---

## M02 — Ville, contacts, épidémie et baseline à règles (S1–S2)

**Objectif :** obtenir une simulation utile sans aucun LLM.

### Tâches

- [x] Définir un format de carte indépendant de Godot : identifiants stables des lieux, graphe de déplacement, positions.
- [x] Construire Corvale et les routines (travail, école, domicile, marché, dispensaire) par agent.
- [x] Implémenter les classes `WorldState`, `Resident`, `Location`, `Contact`, `DiseaseState`, `Scenario`.
- [x] Ajouter transitions S→E→I→R pour le modèle SEIR et un SIR simple en baseline.
- [x] Calculer les transmissions à partir des **contacts simulés** (durée/intensité/paramètres) avec générateur pseudo-aléatoire contrôlé.
- [x] Prévoir politiques de comportement à règles : continuer son activité, réduire les contacts, rester à domicile, se rendre au dispensaire.
- [x] Faire évoluer les croyances à règles en réponse aux annonces ou rumeurs ; garder l'exactitude et la confiance distinctes.
- [x] Ajouter un `SimulationClock` indépendant du temps de rendu Godot.
- [x] Ajouter événements typés pour déplacements, contacts, exposition, changement d'état de santé, message, croyance et décision.
- [x] Ajouter tests des invariants : population conservée ; états sanitaires exclusifs ; absence de contagion sans contact ; propagation compatible avec les paramètres.
- [x] Vérifier qu'un même seed et une même configuration produisent les mêmes événements en mode déterministe.
- [x] Tester 20, 60 et 100 habitants **sans** IA pour jauger la charge (tailles indicatives).

**Livrables :** `simulation/`, baseline fonctionnelle, tests des transitions et seeds.  
**Critère de passage :** une courbe épidémique et une trajectoire d'habitant sont produites sans API, sans moteur graphique et sans intervention manuelle.

---

## M03 — Kafka, stockage, traçabilité et contrats d'événements (S2–S3)

**Objectif :** séparer la source de vérité du transport de données et pouvoir reconstruire l'historique.

### Tâches

- [x] Définir les topics minimaux : `fievre.events`, `fievre.decisions`, `fievre.metrics`, `fievre.invalid`.
- [x] Définir pour chaque événement un schéma **versionné** (`schema_version`) et sa validation (JSON Schema ou Pydantic exporté).
- [x] Exiger `event_id`, `run_id`, `agent_id?`, `type`, `simulated_at`, `processed_at`, `seq`, `causation_id?`, `payload`.
- [x] Pour les événements liés à la décision, ajouter `observed_through`, `world_version`, `provider`, `model`, `memory_ids` et métadonnées d'inférence.
- [x] Définir les règles de partitions et d'ordre (préserver l'ordre par run lorsque nécessaire).
- [x] Implémenter SQLite pour état persistant, événements validés, journal de décisions, documents et snapshots.
- [x] Implémenter une **outbox transactionnelle** : persister changement d'état + événement destiné à Kafka dans la même transaction.
- [x] Publier les événements en arrière-plan, sans faire dépendre la cohérence du monde de la disponibilité instantanée du broker.
- [x] Construire consommateur idempotent, déduplication par `event_id`, reprise après interruption.
- [x] Rejeter/isoler un événement invalide dans `fievre.invalid`, avec motif et alerte ; ne pas interrompre le run.
- [x] Sauvegarder des snapshots périodiques et l'index `run_id → configuration, seed, versions`.
- [x] Tester crash du producteur, doublons, Kafka temporairement indisponible et reprise sans événements perdus ni doubles effets.
- [x] Documenter où vivent flux, état courant, historique, mémoire et corpus (volume, accès, rétention et latence).

**Livrables :** `schemas/`, `events/`, tables/outbox SQLite, tests d'intégration Kafka.  
**Critère de passage :** flux de simulation publié, événements invalides isolés, état reconstruit après redémarrage et absence de double application d'événement.

---

## M04 — Visualisation Godot + passerelle FastAPI (S2–S3)

**Objectif :** rendre la simulation lisible par une personne ne connaissant pas le code.

### Tâches

- [x] Exporter une carte avec les mêmes identifiants de lieux côté Python et Godot.
- [x] Dessiner la ville et ses lieux principaux en Godot 4 ; distinguer information visuelle et règles physiques.
- [x] Créer une passerelle FastAPI avec WebSocket : snapshots, deltas, courbes, état de connexion.
- [x] Interdire à Godot de modifier directement l'état sanitaire ou les croyances : envoyer des **commandes** au backend.
- [x] Montrer les déplacements, états S/E/I/R, horloge simulée et nombre d'agents en direct.
- [x] Ajouter courbes épidémiques et indicateur de consensus dans un HUD synchronisé avec les données.
- [x] Ajouter l'**inspecteur d'agent** : profil, rôle, état, dernière décision, justification, souvenirs consultables, sources.
- [x] Ajouter actions « annoncer bulletin », « injecter rumeur », « fermer marché » (seulement si autorisées par le scénario).
- [x] Afficher les messages visibles et les changements de croyance distinctement des contacts infectieux.
- [x] Faire fonctionner la scène en mode live **et** en mode replay avec le même format de flux.
- [x] Ajouter pause, vitesse de lecture, sélection et filtrage de quartier si possible.
- [x] Tester reconnexion WebSocket et synchronisation après perte temporaire du réseau.

**Livrables :** `apps/godot/`, `backend/api/`, captures de démonstration.  
**Critère de passage :** un observateur peut sélectionner un agent, injecter un événement et comprendre son effet sur une carte et au moins une courbe.

---

## M05 — Mémoire individuelle, base RAG et sécurité temporelle (S3–S4)

**Objectif :** rendre les décisions liées à ce qu'un personnage **a réellement pu apprendre**.

### Tâches

- [x] Implémenter les 5 couches logiques : mémoire de travail, épisodique, sémantique/réflexive, documentaire RAG, relations.
- [x] Créer le **corpus fictif versionné** : bulletins du dispensaire, consignes d'hygiène, décisions du conseil, rumeurs, souvenirs d'une ancienne épidémie.
- [x] Séparer le `ground_truth` du monde des informations publiques et des croyances des habitants.
- [x] Enregistrer, par mémoire/document : `source_event_id`, auteur/source, `created_sim_at`, `available_from`, `received_sim_at`, `agent_id/scope`, version et fiabilité attribuée par l'agent.
- [x] Stocker mémoire et corpus dans SQLite ; activer FTS5 ; tester `sqlite-vec` **ou** une indexation vectorielle locale contrôlée.
- [x] Choisir un modèle d'embeddings local avec version fixée (à benchmarker selon matériel).
- [x] Implémenter recherche hybride (lexicale + sémantique + importance/récence) **après filtrage d'accès et de temps**.
- [x] Créer `MemoryRepository` pour empêcher l'accès à une mémoire privée d'un autre résident.
- [x] Prévoir résumé/synthèse des épisodes à intervalles explicites ; conserver les événements originaux et la provenance.
- [x] Garantir qu'un document publié au jour 4 ne peut pas influencer une décision datée du jour 3.
- [x] Écrire un jeu de questions RAG annotées : document attendu, mémoire attendue, document interdit (futur/non reçu).
- [x] Évaluer manuellement pertinence, précision des sources, rappel pertinent et cas de fuite d'information sur un échantillon défini.
- [x] Tester le rappel d'une conversation vieille de plusieurs jours simulés et son effet sur une décision ultérieure.

**Livrables :** `backend/memory/`, `data/corpus/`, `tests/test_temporal_retrieval.py`, rapport d'évaluation RAG.  
**Critère de passage :** chaque souvenir montré dans l'inspecteur possède une source et une date ; aucune fuite de futur ou de mémoire privée dans les tests.

---

## M06 — Deux modèles génératifs locaux et conversations naturelles (S4)

**Objectif :** rendre visibles de véritables décisions et échanges dépendant des profils, avec **au moins deux LLM locaux de tailles différentes**.

### Tâches

- [x] Réaliser benchmark matériel : mémoire RAM/VRAM, vitesse de génération, taille de contexte, latence à froid/à chaud.
- [x] Installer et épingler au moins **deux modèles génératifs locaux**, p. ex. **Qwen3 1.7B et Qwen3 4B** si compatibles avec le matériel (sinon deux modèles locaux de tailles différentes, documentés).
- [x] Utiliser Ollama ou un moteur local équivalent ; enregistrer identifiants exacts, tags, paramètres, versions et empreintes si accessibles.
- [x] Définir `LLMProvider` asynchrone (prompt, contexte, timeout, génération, tokens, latence, erreurs).
- [x] Établir profils d'agents : intentions, contraintes économiques, relation au dispensaire, expérience, connaissances et priorités.
- [x] Affecter les tailles **selon le rôle/l'expérience**, sans déduire la « capacité cognitive » d'une catégorie sociale.
- [x] Implémenter pipeline : percevoir → retrouver via RAG → interpréter → choisir une intention → produire un échange → mémoriser.
- [x] Ne déclencher les appels qu'en cas d'**événement décisionnel pertinent** (nouvelle rumeur, conflit de sources, crise familiale, fermeture de commerce, etc.).
- [x] Configurer cache de réponses **uniquement dans des contextes strictement identiques** et tracer les hits ; ne pas simuler une décision inédite avec un cache hors contexte.
- [x] Tester deux profils soumis au même message : explications et décisions différentes, cohérentes avec leur mémoire.
- [x] Tester qu'un dialogue modifie effectivement l'état de croyance ou la décision d'au moins un récepteur.
- [x] Ajouter budget maximal d'appels et de tokens par run ; surveiller le coût local mesuré.
- [x] Ajouter logs des sorties de rôle, incohérences, réponses inexploitables et timeouts.

**Livrables :** `backend/agents/providers/`, profils, deux modèles locaux opérationnels, tests et benchmark.  
**Critère de passage :** démonstration instrumentée où les deux tailles de LLM ont réellement été appelées et où un échange modifie une croyance ou une intention. Une panne du modèle ne bloque pas le monde.

---

## M07 — Politiques hybrides, OpenJEV et validation d'actions (S4–S5)

**Objectif :** mapper les intentions générées en actions **bornées, vérifiables et exécutables**.

### Tâches

- [x] Définir le vocabulaire unique d'actions : `GO_TO`, `STAY_HOME`, `OPEN_SHOP`, `CLOSE_SHOP`, `SEEK_CARE`, `SHARE_MESSAGE`, `IGNORE_MESSAGE`, etc.
- [x] Définir un contrat `DecisionProvider.decide(context, allowed_actions)` indépendant du modèle.
- [x] Implémenter 3 adaptateurs : **règles**, **OpenJEV**, **LLM avec sortie structurée** (pour mesurer la valeur ajoutée d'OpenJEV).
- [x] Tester les modèles OpenJEV légers pris en charge par le dépôt ; documenter contraintes réelles de contexte et matériel avant d'en choisir un. *(Open-Jev 2B servi en local sur GPU, voir docs/actions_m07.md)*
- [x] Compacter le contexte pour la décision : intention, état de l'agent, 2–5 souvenirs utiles, faits accessibles, actions autorisées.
- [x] Conserver la différence entre scores OpenJEV et probabilité validée d'un comportement humain : **ne pas les assimiler**.
- [x] Définir la politique de choix : maximum de score ou échantillonnage contrôlé par seed ; journaliser la règle choisie.
- [x] Implémenter `ActionValidator` côté Python : préconditions, ressources, lieu accessible, permissions, `world_version`, temporalité.
- [x] Construire la table de correspondance action → animation Godot ; Godot ne valide pas l'action métier.
- [x] Gestion des défaillances : retry borné, action `NO_OP`/fallback règle, journal d'erreur et compteur.
- [x] Benchmark comparatif OpenJEV vs règles vs LLM structuré : taux d'actions valides, temps, cohérence des décisions annotées, coût. *(3 cas annotés : 2/3 pour chaque politique, docs/actions_m07.md)*
- [x] **Go/no-go** OpenJEV : le garder si robustesse ou efficience mesurées sont acceptables ; sinon conserver adaptateur désactivable avec limites explicites.

**Livrables :** `backend/agents/decisions.py`, `openjev_adapter.py`, jeux de décisions annotés, benchmark.  
**Critère de passage :** aucune action LLM/OpenJEV non conforme ne modifie le monde ; toutes les décisions sont traçables à un contexte et à une validation.

---

## M08 — Temps simulé, exécution synchrone et asynchrone (S5–S6)

**Objectif :** préserver la causalité malgré les différentes latences d'inférence.

### Tâches

- [x] Implémenter un scheduler à horloge simulée explicite, indépendant de l'horloge murale.
- [x] Mode `sync` : collecter les décisions de la même étape, puis appliquer un ordre déterministe documenté.
- [x] Mode `async` : chaque agent a ses échéances et latences réelles ; les retours LLM deviennent des événements proposés, jamais des modifications directes de l'état.
- [x] Distinguer `simulated_at`, `processed_at` (UTC réel), `observed_through` et `effective_at` lorsque nécessaire.
- [x] Lire `world_version` au moment de préparer la décision ; invalider ou réévaluer une action devenue incompatible avant l'application.
- [x] Définir une politique explicite pour résultats tardifs : rejeter/replanifier ou appliquer seulement si les préconditions restent vraies.
- [x] Tester : un habitant **ne peut pas réagir à un bulletin non encore publié/reçu**.
- [x] Compter `temporal_violation_detected`, `stale_decision`, `replan`, `timeout` et les décisions supprimées.
- [x] Mesurer écart événement → Kafka → KPI → Godot (simulated time et wall time distincts).
- [x] Comparer `sync` vs `async` sur le même scénario, avec seeds contrôlés et mêmes définitions de sortie.
- [x] Tester 2 fournisseurs LLM avec latences différentes et un agent « muet » ; s'assurer que le monde continue.

**Livrables :** `scheduler.py`, journal de causalité, tests d'ordre, rapport de comparaison des modes.  
**Critère de passage :** zéro **action acceptée** reposant sur une information future ; violations détectées et comptées ; le mode est sélectionnable en CLI/config.

---

## M09 — Graphes de diffusion et indicateurs d'émergence (S5–S6)

**Objectif :** relier explicitement rumeurs → croyances → comportements → contacts → infections.

### Tâches

- [x] Construire un **graphe physique** à partir des contacts réels simulés : `source`, `cible`, durée, lieu, temps.
- [x] Construire un **graphe de diffusion** distinct : expéditeur, destinataire, message, temps d'envoi, temps de réception, confiance attribuée.
- [x] Utiliser NetworkX pour calculs analytiques ; garder l'historique des arêtes en SQLite.
- [x] Marquer la source de chaque croyance nouvelle et les messages qui la précèdent, sans confondre corrélation et causalité prouvée.
- [x] Calculer au moins un KPI d'**émergence de contexte commun** et le synchroniser avec Godot.
- [x] Mesurer séparément consensus, exactitude, adoption des précautions et fractures entre quartiers.
- [x] Construire tests artificiels : consensus élevé/erreur élevée ; faible consensus ; convergence tardive ; absence de contagion informationnelle.
- [x] Vérifier que le KPI distingue un run avec émergence d'un run sans émergence (preuve B3).
- [x] Calculer taux de contacts, pic infectieux, infections cumulées et retard information→action.
- [x] Rattacher les points KPI aux événements sources (`metric_lineage`) pour audit.
- [x] Dans Godot, afficher séparément les overlays « contacts infectieux » et « diffusion de rumeurs ».
- [x] P2 : pour un changement brusque de consensus, produire la liste d'échanges antérieurs plausiblement contributifs.

**Livrables :** `backend/graphs/`, `backend/metrics/`, overlays Godot, requêtes de traçabilité.  
**Critère de passage :** indicateur live démontré dans deux cas opposés et relié à ses événements bruts.

---

## M10 — Rejeu strict, pannes et auditabilité (S6)

**Objectif :** garantir une soutenance possible même sans LLM ni Kafka disponible en direct.

### Tâches

- [x] Enregistrer pour chaque run : code/commit, fichiers de config, seeds, versions de modèles, prompts, documents et snapshots.
- [x] Enregistrer toutes les décisions appliquées, résultats LLM pertinents, événements, ordres et timestamps simulés.
- [x] Créer un moteur `replay` qui lit événements/snapshots **sans appeler** Ollama, OpenJEV ou autre service IA.
- [x] Faire consommer à Godot le **même protocole** en live et en replay.
- [x] Calculer un hash canonique des événements et des séries d'indicateurs ; comparer original vs rejeu.
- [x] Tester replay après suppression/arrêt des services d'inférence et de Kafka (archive locale suffisante).
- [x] Tester entrée invalide, doublons Kafka, interruption du backend, absence de modèle, timeout, réponse hors rôle et sortie non structurée.
- [x] Ajouter traces et compteurs d'incidents consultables dans le rapport.
- [x] Réaliser un run complet de démonstration, archivé dans `data/sample_runs/` ou dans un artefact lié au dépôt.

**Livrables :** `backend/replay/`, jeu de replay, tests de hachage, guide « démo sans IA ».  
**Critère de passage :** même séquence d'état/visualisation et mêmes KPI au rejeu, sans aucun appel d'inférence. Tout écart doit échouer au test.

---

## M11 — Sobriété, énergie, empreinte carbone (S6–S7)

**Objectif :** mesurer le compromis qualité/coût au lieu de l'affirmer.

### Tâches

- [x] Instrumenter chaque appel de modèle : nom/version, agent, tokens entrée/sortie lorsqu'accessibles, latence, succès/échec.
- [x] Calculer appels/run, tokens/run, durée/run, coûts en temps/ressources et KPI scientifiques associés.
- [x] Ajouter **CodeCarbon** pour estimer la consommation locale (CPU/GPU/RAM selon mode et couverture de l'outil).
- [x] Capturer énergie estimée (kWh) et émissions estimées (gCO₂eq) avec version CodeCarbon, région/intensité et paramètres déclarés.
- [x] Identifier et déclarer les limitations : instrumentation partielle, énergie du système partagé, matériel non mesuré, comparabilité des runs.
- [x] Mesurer baseline à règles, hybride 2 LLM locaux, et si matériel/budget le permet « tous avec le grand modèle » sur population réduite.
- [x] Calculer métriques d'efficience : joules estimés/décision utile, tokens/décision, coût par amélioration du KPI, pannes et temps de réponse.
- [x] Tester une stratégie de sobriété : éviter les appels sans événement, tailles de modèles adaptées aux rôles, résumé différé, recherche RAG limitée.
- [x] Ne **jamais** déclarer « zéro émission » pour une consommation non instrumentée.

**Livrables :** `backend/observability/`, `results/costs.csv`, `results/carbon.csv`, figures comparatives.  
**Critère de passage :** coût de chaque run consultable ; incertitudes et périmètre de CodeCarbon clairement exposés.

---

## M12 — Campagne d'expériences reproductibles (S7)

**Objectif :** obtenir des conclusions étayées par des répétitions, comparaisons et contrôles.

### Tâches

- [x] Figer le commit du moteur, la version du corpus et les modèles avant la campagne principale.
- [x] Préenregistrer dans `docs/experiment_plan.md` hypothèses, variables, KPI, seeds, critères d'inclusion/exclusion.
- [x] Exécuter **≥ 5 runs par configuration et ≥ 2 configurations** ; privilégier seeds appariés lorsque possible.
- [x] Comparer au minimum `rule_based` vs `hybrid_llm`, avec paramètres épidémiologiques identiques.
- [x] Tester au moins un choc informationnel : bulletin précoce vs tardif, ou rumeur injectée vs non injectée.
- [x] Comparer `sync` et `async` sur scénarios identiques (hypothèse déclarée avant résultats). *(5 graines, 18 agents Phi-4 : retard 5,6 à 7 h, infections plus élevées dans 3 graines sur 5 ; docs/resultats_conformite.md)*
- [x] Évaluer contributions de RAG, OpenJEV, taille de modèle et allocation hybride via **ablations ciblées**, si budget suffisant. *(RAG sans effet ; hybride contre tout grand sur 5 graines ; autonomie et messages sur 5 graines ; OpenJEV limité à 3 cas annotés)*
- [x] Produire tableaux par seed : consensus, exactitude, infections, contact rate, latence, coût, incidents.
- [x] Présenter moyenne et dispersion (écart-type, médiane/étendue ou intervalle de confiance si pertinent, méthode explicitée).
- [x] Distinguer variation stochastique, effet de configuration et artefacts potentiels du LLM.
- [x] Inscrire aussi les résultats négatifs, les échecs d'intégration et les limitations ; éviter toute prétention de validité sanitaire humaine.
- [x] Vérifier que chaque chiffre/figure peut être régénéré avec scripts et données enregistrés.

**Livrables :** `results/runs/`, `results/figures/`, `experiments/analyze.py`, `results/summary.csv`.  
**Critère de passage :** toutes les conclusions principales s'appuient sur les runs, leurs dispersions et une baseline explicite.

---

## M13 — Qualité, charge, robustesse et optimisation finale (S7–S8)

**Objectif :** défendre des choix d'architecture fondés sur des mesures.

### Tâches

- [x] Faire tourner au moins deux tailles de population ; préparer la démo de comparaison si réalisable.
- [x] Mesurer débit Kafka, latence de mise à jour Godot, latence d'indicateurs, temps de décision LLM et mémoire consommée.
- [x] Simuler un pic d'événements, un agent bloqué, un modèle indisponible et des messages invalides.
- [x] Vérifier qu'un incident isolé n'arrête pas le monde et que les compteurs sont visibles.
- [x] Comparer coût et qualité « petit LLM », « grand LLM », « hybride », agents à règles.
- [x] Ajuster fréquence de raisonnement, nombre de souvenirs, taille des contextes et granularité des événements.
- [x] P2 : mesurer effet de charge sur `event_at → metric_at` et distinguer latence réelle vs temps simulé.
- [x] Auditer confidentialité des souvenirs, dates, vecteurs et prompts ; interdire la connaissance globale implicite.
- [x] Tester de nouveau replay et métriques après toute optimisation.
- [x] Rédiger `docs/architecture_decisions.md` (ADR), avec raisons, alternatives rejetées, compromis et limites.

**Livrables :** tableau des performances, ADR, rapport d'incidents, état du système stabilisé.  
**Critère de passage :** aucun blocage critique en démo, régression absente sur replay et causalité, limites quantifiées.

---

## M14 — Documentation, rapport et soutenance (S8)

**Objectif :** transformer le code et les runs en dossier d'ingénierie défendable.

### Tâches

- [x] Rédiger `README.md` : prérequis, matériel, modèles, installation, lancement, configs, changement de population, modes sync/async.
- [x] Documenter les diagrammes UML : cas d'utilisation, composants, classes, séquences décision/replay, états santé, déploiement.
- [x] Documenter les choix d'architecture de données : Kafka, SQLite, vecteurs, provenance, snapshots, outbox.
- [x] Documenter le pipeline complet « réception d'information → RAG → LLM → OpenJEV/règles → validation → action → Kafka → KPI → Godot ».
- [x] Décrire méthode scientifique, KPI d'émergence, baseline, runs répétés, contrôles, dispersion, limites et biais des modèles.
- [x] Joindre tableaux de coût, bilan d'énergie/carbone estimé et comparaison avec apport des LLM.
- [x] Vérifier les exigences A1–F6 dans la matrice de traçabilité ci-dessous ; joindre preuves test/figures/captures.
- [ ] Exécuter l'installation à froid sur une deuxième machine ou environnement vierge. *(venv vierge sur la même machine ; guide docs/installation.md et script scripts/verifier_installation.py prêts)*
- [x] Préparer la démo : lancement, inspection d'agent, annonce/rumeur, courbes, bascule sync/async, replay sans LLM.
- [x] Faire un essai de soutenance « incident » : LLM arrêté, Kafka temporairement interrompu, replay de secours.
- [x] Taguer une release et figer dépendances, corpus, configs, exemples et figures. *(tags v1.0.0 puis v1.1.0 avec le jeu 3D, `requirements.lock`)*
- [x] Fournir dépôt Git, rapport technique/scientifique et support de présentation. *(support : docs/support_soutenance.md et deck de 14 diapositives)*

**Livrables :** dépôt final, rapport, UML, support, vidéo/captures si souhaité, run archivé.  
**Critère de passage :** tous les points de la définition de terminé (section 0.2) passent en démonstration.

---

## 2. Architecture cible (à implémenter par incréments)

```mermaid
flowchart TD
  G["Godot 4 : carte, inspecteur, KPI, actions"] <-->|"WebSocket / commandes"| API["FastAPI : passerelle"]
  API <--> ENG["Python : moteur autoritatif / clock / SEIR"]
  ENG <--> ORCH["Orchestrateur des agents"]
  ORCH --> RL["Agents à règles"]
  ORCH --> SLM["LLM local 1 : petit modèle"]
  ORCH --> BLM["LLM local 2 : grand modèle"]
  ORCH --> OJ["OpenJEV : choix borné facultatif"]
  ORCH <--> MEM["SQLite + FTS5 + vecteurs : mémoire / corpus RAG"]
  ENG <--> GRAPH["NetworkX : contacts + information"]
  ENG --> OUT["SQLite : état + outbox + snapshots"]
  OUT --> K["Kafka : events / decisions / metrics / invalid"]
  K --> M["Consommateur de métriques / audit"]
  M --> API
  M --> HIST["Historique : runs / tableaux / figures"]
  CC["CodeCarbon + télémétrie"] -.-> ENG
  CC -.-> ORCH
```

### 2.1 Règles non négociables de conception

1. **Python est la source de vérité.** Godot représente l'état et envoie des commandes ; il ne décide ni l'infection ni la validité d'une action.
2. **Le moteur ne dépend pas d'un fournisseur LLM.** Le remplacer par une policy à règles doit être trivial.
3. **Les agents ne voient que l'information disponible pour eux à ce moment simulé.** Le RAG applique d'abord les filtres d'accès et de temps.
4. **Une réponse LLM tardive est une proposition à valider.** Elle ne réécrit jamais une action passée.
5. **Chaque effet important laisse une preuve :** état, événement, contexte de décision, sources récupérées, métriques calculées.
6. **Les vecteurs ne sont pas la source de vérité.** Les événements/souvenirs canoniques avec provenance restent dans le stockage structuré.
7. **Kafka n'est pas seul garant de l'exactly-once applicatif.** Outbox et consommateurs idempotents rendent les effets robustes.
8. **Le replay ne regénère jamais les actions.** Il reproduit le journal enregistré avec le même ordonnanceur de lecture.
9. **Le calcul d'empreinte carbone est une estimation instrumentée**, avec périmètre et incertitudes.
10. **Graphify n'est pas un substitut à NetworkX ni à la mémoire temporelle.** Son utilisation est optionnelle hors chemin critique.

### 2.2 Stack de référence

| Couche | Choix initial | Alternative/condition |
|---|---|---|
| Interface | Godot 4 / GDScript | Aucune : imposé |
| Backend/scheduler | Python 3.11+ | `asyncio` et ordonnanceur maison documenté |
| Gateway | FastAPI + WebSocket | Garder protocole simple |
| Événements | Apache Kafka | Broker unique local en développement |
| État, log, corpus | SQLite + WAL + FTS5 | PostgreSQL uniquement si besoin prouvé |
| Vecteurs | sqlite-vec ou index local équivalent | fallback lexical testé |
| Graphe | NetworkX | Sans base de graphe dédiée au départ |
| LLM local petit | Qwen3 1.7B (exemple) | Tester selon RAM/VRAM |
| LLM local grand | Qwen3 4B (exemple) | Tester selon RAM/VRAM |
| Inference | Ollama | Compatible local ou équivalent |
| Décision bornée | OpenJEV (pilote) | Règles ou LLM structuré si non concluant |
| Carbone/énergie | CodeCarbon | Documenter ce qui reste non mesuré |
| Packaging | Docker Compose + Godot natif | Minimiser services et coûts |

> Les modèles cités sont **des candidats à benchmarker**, pas des versions définitivement retenues. Leur disponibilité exacte, taille quantifiée, qualité et capacité à coexister sur le matériel doivent être confirmées avant le jalon M06.

---

## 3. Arborescence cible du dépôt

```text
fievre-grise/
├── apps/
│   └── godot/                     # scènes, HUD, inspection, replay
├── backend/
│   ├── api/                       # FastAPI + WebSocket
│   ├── simulation/                # world, clock, scheduler, SEIR
│   ├── agents/
│   │   ├── cognition.py           # percevoir / récupérer / interpréter
│   │   ├── policies.py            # baseline à règles
│   │   ├── decisions.py           # actions et validation
│   │   └── providers/             # ollama, openjev, règles
│   ├── memory/                    # mémoire, RAG et provenance
│   ├── graphs/                    # contacts et diffusion informationnelle
│   ├── events/                    # schemas, kafka, outbox, snapshots
│   ├── metrics/                   # épidémie, consensus, coûts
│   ├── observability/             # télémétrie, CodeCarbon
│   ├── replay/                    # replay sans inference
│   └── experiments/               # exécuteurs, analyse, figures
├── configs/
│   ├── scenarios/                 # Corvale et interventions
│   ├── models/                    # 2+ modèles locaux
│   └── runs/                      # tailles, seeds, modes
├── data/
│   ├── corpus/                    # fiction datée et versionnée
│   └── sample_runs/               # artefact pour démo
├── schemas/                       # événements validés/versionnés
├── tests/                         # unitaires, intégration, replay
├── docs/                          # protocole, UML, ADR, manuel
├── results/                       # runs, tables, graphiques
├── infra/                         # compose et scripts
└── README.md
```

---

## 4. Spécifications minimales à figer

### 4.1 Configuration d'un run (exemple indicatif)

```yaml
run:
  id: auto
  seed: 4207
  days: 14
  execution_mode: sync        # sync | async
  population: 60             # sans modifier le code
  scenario: corvale_rumor
population_policy:
  rule_based: 42
  small_llm: 12
  large_llm: 6
models:
  small: qwen3:1.7b          # valeur candidate, à vérifier sur le matériel
  large: qwen3:4b            # valeur candidate
  decision_provider: openjev # openjev | structured_llm | rules
experiment:
  epidemic_model: seir
  rumor_injection_day: 2
  official_announcement_day: 4
recording:
  events: true
  decisions: true
  snapshots: true
  metrics: true
```

Les comptes de rôles doivent totaliser la population, sinon la configuration est refusée. Utiliser un fichier distinct pour les paramètres de maladie, la cadence et les hypothèses du scénario.

### 4.2 Contrat minimal d'un événement

```json
{
  "schema_version": 1,
  "event_id": "evt-00184",
  "run_id": "run-0042",
  "seq": 184,
  "event_type": "agent.action.applied",
  "agent_id": "resident-07",
  "simulated_at": 345600,
  "processed_at": "2026-11-12T21:35:18Z",
  "causation_id": "decision-0068",
  "payload": {"action": "STAY_HOME", "location_id": "home-07"}
}
```

La convention `simulated_at` représente ici des secondes depuis le début du run. Pour la décision source, conserver aussi `observed_through`, version d'état, informations récupérées, modèle utilisé, sorties, validation et temps de traitement.

### 4.3 Invariants à tester automatiquement

- **Santé :** un individu ne possède qu'un état S/E/I/R à la fois ; une infection doit provenir d'un mécanisme épidémiologique documenté.
- **Temps :** aucun agent n'applique une information reçue après son instant de décision ; aucun résultat LLM rétroactif.
- **Mémoire :** pas de lecture d'une mémoire privée étrangère ; pas d'accès à un bulletin futur ; toute mémoire a une source.
- **Actions :** toutes les intentions doivent devenir une action valide ou un fallback enregistré ; aucune action illégale appliquée.
- **Données :** schémas versionnés ; événements invalides isolés ; idempotence des traitements.
- **Replay :** journal et métriques identiques au run original, sans LLM.
- **Expérience :** chaque résultat indique config, seed, versions, données utilisées et code de génération.

---

## 5. Matrice de traçabilité « sujet → preuve »

| Exigence | Jalon(s) | Preuve attendue |
|---|---|---|
| A1 mémoire individuelle | M05, M06 | Souvenir ancien utilisé dans décision |
| A2 échanges qui changent les croyances/actions | M06, M09 | Dialogue et transition traçable |
| A3 profils distincts | M06, M12 | Test même stimulus, décisions différentes |
| A4 défauts LLM tolérés | M07, M10 | Log et compteurs d'incidents |
| A5 deux tailles de LLM | M06, M11 | Deux modèles réellement exécutés, bench |
| A6 agents à règles + LLM | M02, M06 | Population hybride configurable |
| B1 définition du contexte commun | M00 | KPI et critères écrits avant résultats |
| B2 indicateur live | M04, M09 | HUD synchronisé |
| B3 émergence vs non-émergence | M09, M12 | Deux scénarios contrastés |
| B4 causalité discutée | M09, M12 (P2) | Remontée aux échanges précédents |
| C1 événements via Kafka | M03 | Topics, messages, schémas |
| C2 population paramétrable | M01, M02 | CLI/config sans changement de code |
| C3 deux timestamps | M03, M08 | Simulé vs traité, persistés |
| C4 sync + async | M08 | Deux modes exécutables |
| C5 comparaison des modes | M08, M12 | Hypothèse + résultats + coûts |
| C6 cohérence temporelle | M05, M08 | Tests de futur et compteur de violations |
| C7 latence event→KPI | M08, M13 (P2) | Distribution sous charge |
| C8 deux populations en démo | M13 (P2) | Comparaison live |
| D1 rendu Godot live | M04 | Carte et état du monde visibles |
| D2 inspection d'un agent | M04–M06 | Mémoire + justification ; règle si agent à règles |
| D3 injection d'événements | M04, M09 | Propagation observée |
| E1 comparaison baseline | M02, M12 | Baseline même monde et mêmes scénarios |
| E2 ≥5 runs par config, ≥2 configs | M12 | CSV et analyses avec dispersion |
| E3 replay sans appel LLM | M10 | Replay vérifié par hash |
| E4 coût des runs | M11, M12 | Appels, tokens, temps, énergie mesurable |
| E5 bénéfice de l'hybridation | M11–M13 | Comparaison avec grand modèle partout à échelle faisable |
| F1 RAG dans décisions | M05, M06 | Documents récupérés et contexte de décision |
| F2 évaluation de pertinence RAG | M05 | Échantillon annoté et résultats |
| F3 architecture de données justifiée | M03, M05 | ADR + schéma de stockage |
| F4 schémas versionnés + quarantaine | M03 | Contrat + test invalid |
| F5 requêtes inter-runs | M12 | Analyses reproductibles |
| F6 traçabilité KPI→événements | M09, M10 | Audit depuis une métrique |

---

## 6. Calendrier pragmatique sur 8 semaines

| Semaine | Fil « moteur, agents, science » | Fil « interface, data, validation » | Démo interne de fin de semaine |
|---|---|---|---|
| 1 | Cadrage, modèle, seed, SIR de base | Repo, configs, Godot squelette | Simulation à règles en console |
| 2 | SEIR spatial, contacts, politiques à règles | Kafka, SQLite, carte Godot initiale | Habitants et états sur la carte |
| 3 | Contrats et moteur robuste | FastAPI/WebSocket, outbox, corpus RAG | Bulletin injecté → événement → Godot |
| 4 | Mémoire, retrieval, 2 modèles LLM locaux | Inspecteur, tests de provenance, benchmark | Deux agents de rôles différents conversent |
| 5 | OpenJEV, décisions hybrides, validation | Graphes contact/information, KPI | Rumeur modifie croyance et déplacement |
| 6 | Sync/async, décisions tardives, replay | CodeCarbon, métriques, tests de panne | Rejeu complet sans LLM |
| 7 | Campagne ≥5 runs/config, coût et analyse | Bench Godot/Kafka, figures, rapport initial | Résultats baseline vs hybride |
| 8 | Régressions, conclusion scientifique | UML, documentation, répétition soutenance | Démo finale et release |

**Attention :** ce plan est dense pour deux étudiants. Faire passer **P0** avant tout ajout de P2. En cas de retard, supprimer les visualisations avancées et les ablations secondaires ; ne pas supprimer Kafka, RAG, les deux modèles LLM, le replay ou la baseline.

---

## 7. Portes de validation (« go / no-go »)

### Gate G1 — Fin semaine 2

- [x] Une simulation à règles complète et reproductible tourne.
- [x] Population configurable sans édition du code.
- [x] Épidémie et comportements représentés dans une sortie testable.
- [x] Toute infection vient du moteur, pas de l'IA.

**Sinon :** ne pas commencer l'orchestration LLM ; finir le moteur et ses invariants.

### Gate G2 — Fin semaine 4

- [x] Kafka transporte les événements ; SQLite conserve la source de vérité.
- [x] Godot affiche l'état en direct et permet une injection.
- [x] Mémoire personnelle et RAG temporel testés.
- [x] Deux modèles **génératifs locaux** de tailles distinctes fonctionnent réellement.

**Sinon :** limiter le nombre d'agents et la taille des modèles ; préserver les deux tailles et la traçabilité.

### Gate G3 — Fin semaine 6

- [x] Sync/async et validation temporelle fonctionnent.
- [x] OpenJEV est benchmarké ou son abandon justifié ; l'interface de décision reste stable.
- [x] Les principaux KPI sont visibles, avec provenance.
- [x] Replay sans IA égal au run enregistré.
- [x] Coûts d'inférence enregistrés, CodeCarbon instrumenté sur les runs locaux.

**Sinon :** geler les fonctionnalités non essentielles et traiter replay/causalité en priorité.

### Gate G4 — Soutenance

- [x] ≥5 runs/config sur ≥2 configs avec dispersion.
- [x] Comparaison baseline et justification de l'usage des LLM.
- [x] Rapport, UML, README et corpus fictif finalisés.
- [x] Démo live + démo replay de secours. *(répétition automatisée ; démonstration manuelle devant le jury à faire)*
- [x] Capacité à expliquer les limites et les résultats négatifs.

---

## 8. Protocole expérimental initial — hypothèses falsifiables

> À figer au jalon M00, avant l'analyse des résultats. Les comparaisons ci-dessous sont des **propositions** et ne préjugent pas des résultats.

| Hypothèse | Variation indépendante | Résultat à mesurer | Contrôle |
|---|---|---|---|
| **H1 — Information précoce** : un bulletin précoce améliore la compréhension et réduit les contacts | Jour de publication du bulletin | Exactitude des croyances, contacts, cumul infecté | Même seed, maladie, population |
| **H2 — Coût social** : aider les commerçants à s'isoler change leur conduite | Aide financière fictive oui/non | Ouvertures, déplacements, contacts, infections | Même profil et conditions initiales |
| **H3 — LLM vs règles** : le raisonnement apporte un effet mesurable | Baseline règles vs hybride LLM | Consensus, diversité des réponses, coût, infections | Même scénario et seeds appariés |
| **H4 — Mémoire** : l'absence de retrieval change la stabilité des croyances | RAG/mémoire activés vs désactivés | Reversals de croyance, cohérence, coût | Même population et annonces |
| **H5 — Temps** : le mode async change la propagation d'information | `sync` vs `async` | Délai réception→action, consensus, pic, coût | Mêmes agents et événement initial |
| **H6 — Hybridation** : différents modèles réduisent le coût à performance comparable | Petit+grand+règles vs davantage de grand modèle | Joules/tokens/temps vs métriques d'émergence | Comparaison à échelle compatible |

### Matrice minimale et extensions

**Obligatoire :**

- [x] Configuration A : **agents à règles**, 5 seeds ou plus.
- [x] Configuration B : **hybride avec 2 LLM locaux de tailles distinctes**, 5 seeds ou plus.
- [x] Même scénario de base, mêmes paramètres, seeds appariés autant que possible.
- [x] Figures avec dispersion + discussion des limites ; pas de conclusion sur un run unique.

**Extension si le budget le permet :**

- [x] A/B répété avec bulletin précoce vs tardif.
- [x] Hybride `sync` vs `async`, ≥5 runs de chaque configuration étudiée. *(5 graines, docs/resultats_conformite.md)*
- [x] RAG activé/désactivé, uniquement avec une hypothèse explicite.
- [ ] OpenJEV vs LLM structuré ; comparer décision valide et coûts. *(3 cas annotés uniquement ; campagne non exécutée)*
- [x] Population N faible vs N élevé ; comparer latence et phénomènes.

**Fichiers à conserver pour chaque run :** `config.yaml`, `seed.json`, `events.jsonl`, `decisions.jsonl`, `metrics.csv`, `costs.csv`, `carbon.json` si mesuré, `snapshot/`, `summary.json`.

---

## 9. Tableau de bord d'avancement (à remplir chaque semaine)

| Champ | Valeur à mettre à jour |
|---|---|
| Semaine courante | S8 (15 novembre 2026) |
| Dernier jalon validé | M13 ; M12 et M14 partiels |
| Bloquant principal | Installation sur une seconde machine non réalisée |
| Dernier run valide | `results/m12-rag/58757-without` |
| Dernier run rejouable sans IA | `data/replays/Corvale_M10.jsonl` (337 états revérifiés) |
| Modèle local petit / grand | Gemma 3 1B / Gemma 3 4B (GGUF, empreintes dans `configs/models`) |
| Nombre de configurations mesurées | 5 (règles, hybride, bulletin tardif, hybride sans retrieval, pilotes sync/async) |
| Runs valides par configuration | 5 |
| Taux de décisions invalides | 0 sur 504 dans les runs hybrides M12 ; 2,8 % de replis sans retrieval |
| Violations temporelles acceptées | **0 visé** |
| Couverture des exigences A1–F6 | Voir `docs/tracabilite.md` (vérifié, pilote ou partiel par exigence) |
| Risques à traiter la semaine prochaine | Démonstration manuelle sur le poste du jury ; installation à froid |

### Checklist finale de publication

- [ ] Toutes les cases **P0** des jalons M00–M14 validées. *(restent l'installation sur une seconde machine et la remise finale)*
- [x] Release avec dépendances et versions de modèles documentées. *(v1.0.0)*
- [x] Corpus fictif et scénarios inclus.
- [x] Modes sync/async et taille de population paramétrables.
- [x] 2+ LLM locaux réellement utilisés + baseline à règles.
- [x] OpenJEV documenté comme facultatif/benchmarked, sans confusion avec les LLM génératifs.
- [x] Godot : état live, agent inspecté, événement injecté, métriques visibles.
- [x] Kafka : schémas versionnés, isolation erreurs, outbox/idempotence.
- [x] RAG : provenance, accès, temps, pertinence évaluée.
- [x] Replay sans LLM confirmé par test automatisé.
- [x] ≥5 runs/config, ≥2 configs, dispersion et comparaisons disponibles.
- [x] Coûts et bilan énergétique/carbone estimatif documentés.
- [x] Rapport scientifique et technique, diagrammes UML, README et support oral prêts.

---

## 10. Références internes et prudence méthodologique

- **Source du sujet :** `Mondes-Vivants_Projet-5A-IABD.html` — fiche FIÈVRE GRISE, objectifs, contraintes A1–F6 et livrables.
- **Dossier de conception précédent :** `Fievre_Grise_Dossier_Architecture_UML.pdf` — proposition détaillée à recouper avec les tests et mesures effectifs.
- **Poster précédent :** architecture en couches Godot / Python / Kafka / mémoire / graphes / CodeCarbon et 2+ LLM locaux.
- **Choix d'ingénierie proposés :** SQLite + FTS5 + vecteurs, NetworkX, OpenJEV, CodeCarbon, FastAPI, outbox, hybride, etc. Ce sont des recommandations, **pas des obligations du sujet** sauf indication contraire dans la section 0.1.
- **Validité :** la simulation modélise une maladie fictive ; ses résultats ne doivent pas être présentés comme des prévisions ni comme une étude validée du comportement humain réel.

**Règle de pilotage :** chaque milestone est clos par une démonstration reproductible et un test ou un artefact vérifiable, pas simplement par du code écrit.
