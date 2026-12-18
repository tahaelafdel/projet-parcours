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

[Trace synchrone](historique/verification_m08_sync.json) · [Trace asynchrone](historique/verification_m08_async.json).

La passerelle utilisée par Godot peut aussi activer l’ordonnanceur avec `python -B -m backend.api --local-models --config configs/runs/baseline.yaml`. Dans la configuration, régler `mode` sur `sync` ou `async`. Cette session utilise les deux profils du pilote, à raison de trois requêtes maximum, déclenchées aux rendez-vous de décision après une nouvelle réception. Le journal et ses compteurs sont consultables sur `/causality`. Le comportement à règles reste le mode par défaut.

Le test d’intégration confirme qu’un bulletin privé prévu pour 16 h ne déclenche aucune requête à 8 h. À 16 h, il entre dans le contexte du fournisseur simulé et la décision validée apparaît dans l’état transmis à Godot. Dans la fenêtre Godot, une décision réelle du Gemma 1B a été acceptée au pas 8 et la scène a atteint le pas 10 après reconnexion. Le 4B a été vérifié dans le pilote console.

## Mesure Kafka → KPI → Godot

La baseline à 20 habitants a publié 5 310 événements. Godot a reçu les 337 points KPI dans l’ordre, du pas 0 à 336. Le WebSocket dédié `/kpi/{run_id}` lit la projection SQLite passée avec `--projection`. Le script `VerifyKpiM08.gd` alimente le composant de courbe et horodate la réception. Le temps simulé est en secondes dans ces événements. Les quatre horodatages du trajet sont en temps réel.

| Segment | Médiane | P95 |
|---|---:|---:|
| Événement → réception du lot Kafka | 10,389 s | 11,271 s |
| Réception du lot → projection | 203 ms | 486 ms |
| Projection → réception dans Godot | 78,251 s | 78,496 s |
| Événement → réception dans Godot | 88,956 s | 89,853 s |

Cette mesure a été faite par lots. Les délais incluent le lancement séquentiel des outils et une relance du lecteur Godot. Ils ne mesurent pas la latence en direct ni l’affichage à l’écran. [Relevé brut](historique/verification_m08_kpi.json).

Le journal de causalité expose les compteurs de violations, de réponses périmées, de replanifications, de délais dépassés et de décisions écartées dès le démarrage. La politique actuelle rejette les réponses périmées sans les replanifier.


## Décisions tardives appliquées (16 novembre 2026)

La politique d’origine écarte en mode asynchrone toute réponse arrivée après son pas (`stale_decision`). Avec elle, un modèle plus lent qu’un pas ne décide jamais. L’ordonnanceur accepte désormais une seconde politique, `late="apply"` : les demandes partent à l’heure de décision avec le contexte de ce pas, sont traitées en file par le serveur du modèle, et chaque réponse s’applique au pas où elle arrive si l’action est encore possible. La décision porte `observed_through` (le pas de l’information), `effective_at` (le pas d’application) et `delay_ticks`. Aucune information postérieure à la demande n’entre dans la décision : la cohérence temporelle (C6) est conservée, et l’habitant agit simplement en retard, sur une information qui a vieilli. Un habitant dont la réponse précédente n’est pas encore arrivée ne reçoit pas de nouvelle demande : les agents lents décident moins souvent. La passerelle utilise cette politique pour OpenJEV et les modèles sur GPU ; la politique d’origine reste celle du pilote Gemma M08. Tests : `tests/test_async_tardif.py`.
