# M08 · Pilote d’ordonnancement

Le pilote utilise le scénario Corvale, la graine 4207 et les deux serveurs Gemma de M06. Il prépare les demandes au pas 88, après le bulletin public du pas 81. La même configuration est utilisée pour les deux modes.

```text
python -B -m backend.agents.temporal_demo --mode sync
python -B -m backend.agents.temporal_demo --mode async
```

En synchrone, l’ordonnanceur attend les réponses ou leur échéance. Il traite les réponses par identifiant d’agent et le moteur applique les actions dans l’ordre de sa propre itération déterministe. En asynchrone, il relève seulement les réponses terminées. Une action devient périmée dès que le pas ou la version du monde change. Le pilote rejette ces retours, garde la décision à règles et ne les replanifie pas. Il laisse une seconde réelle entre les pas tant que des demandes restent en attente. Une tentative est bornée à huit secondes. Les tests isolent aussi un agent qui ne répond jamais.

Le journal distingue l’instant simulé de création, la dernière observation autorisée, la version du monde et le pas d’application. Ces valeurs sont exprimées en heures simulées. La date de traitement est en UTC réel. Le validateur bloque une observation future et journalise le rejet. Les compteurs sont épars. Une clé absente vaut zéro. La politique ne déclenche aucune replanification.

| Mode | Appliquées | Périmées | Pas final | S / E / I / R |
|---|---:|---:|---:|---|
| Synchrone | 2 | 0 | 97 | 39 / 9 / 10 / 2 |
| Asynchrone | 0 | 2 | 97 | 39 / 9 / 10 / 2 |

[Trace synchrone](verification_m08_sync.json) · [Trace asynchrone](verification_m08_async.json).

La passerelle utilisée par Godot peut aussi activer l’ordonnanceur avec `python -B -m backend.api --local-models --config configs/runs/baseline.yaml`. Dans la configuration, régler `mode` sur `sync` ou `async`. Cette session utilise les deux profils du pilote, à raison de trois requêtes maximum, déclenchées aux rendez-vous de décision après une nouvelle réception. Le journal et ses compteurs sont consultables sur `/causality`. Le comportement à règles reste le mode par défaut.

Le test d’intégration de la passerelle conclut qu’un bulletin privé prévu pour 16 h ne déclenche aucune requête à 8 h. À 16 h, le bulletin entre dans le contexte du fournisseur simulé et la décision validée apparaît dans l’état transmis à Godot. La démonstration complète dans la fenêtre Godot avec les modèles réels et la mesure de latence Kafka → KPI → Godot restent à faire.
