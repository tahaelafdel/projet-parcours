# Matrice de traçabilité A1–F6

État des preuves disponibles au 15 novembre 2026. « Partiel » signale un résultat de pilote, une limitation d'intégration ou une validation encore à réaliser. Les résultats M12 synchrones utilisent les prompts antérieurs à la correction de confidentialité M13.

| ID | État | Preuve ou travail restant |
| --- | --- | --- |
| A1 | Partiel | [Mémoire à 48 h](memoire_m05.md) et tests de recherche. L'effet d'un souvenir ancien sur une décision LLM en run long reste à isoler. |
| A2 | Partiel | [Pilote de dialogue](verification_m06.json) et [graphes M09](graphes_m09.md). L'effet du dialogue en campagne longue reste à isoler. |
| A3 | Pilote | [Deux profils face au bulletin](verification_m06.json) ont choisi des actions différentes. |
| A4 | Vérifié en test | [Incidents et replis](incidents_m13.md). |
| A5 | Vérifié en pilote | [Deux Gemma locaux](modeles_m06.md) et [comparaison](comparaison_modeles_m13.md). |
| A6 | Partiel | [Campagne hybride](experiment_hybrid_m12.md) avec 42/12/6 agents. L'allocation complète est fixée par scénario. |
| B1 | Vérifié | [Définition et seuils](kpis.md) préenregistrés. |
| B2 | Pilote | [Indicateur et interface](graphes_m09.md). |
| B3 | Partiel | [Cas synthétiques contrastés](graphes_m09.md). La campagne A/B présente E=0 dans les paires relevées. |
| B4 | Partiel | [Traçabilité des graphes](graphes_m09.md). Une chaîne enregistrée ne suffit pas à démontrer une cause. |
| C1 | Vérifié | [Contrats et flux Kafka](events_m03.md). |
| C2 | Vérifié pour la baseline | [Lancement paramétré](../README.md) et [trois populations](charge_m13.md). |
| C3 | Vérifié | [Temps simulé et traité](events_m03.md). |
| C4 | Pilote | [Ordonnanceur et modes](temps_m08.md). |
| C5 | Partiel | [Comparaison appariée réduite](experiment_async_m12.md). Le contraste complet H5 reste ouvert. |
| C6 | Vérifié en test | [Audit temporel et prompt](audit_memoire_m13.md). |
| C7 | Mesuré | [Événement vers projection sous charge](charge_m13.md). Le rendu à l'écran reste distinct. |
| C8 | Partiel | [Runs à 20, 60 et 120 habitants](charge_m13.md). La comparaison interactive reste à répéter. |
| D1 | Pilote | [Visualisation Godot](visualisation_m04.md). |
| D2 | Vérifié en répétition automatisée | [Inspection](visualisation_m04.md), [mémoire](memoire_m05.md) et [répétition du 15 novembre](demo_soutenance.md). La démonstration manuelle devant le jury reste à faire. |
| D3 | Pilote | [Injection et propagation](visualisation_m04.md). |
| E1 | Vérifié | [Cinq paires règles–hybride](experiment_hybrid_m12.md). |
| E2 | Vérifié | [Tableaux par graine et dispersion](resultats_m12.md). |
| E3 | Vérifié | [Rejeu scellé hors inférence](rejeu_m10.md). |
| E4 | Partiel | [Coûts et carbone](sobriete_m11.md) et [coûts M12](experiment_hybrid_m12.md). L'énergie des runs longs M12 n'a pas été mesurée. |
| E5 | Partiel | [Pilote tout grand à 12 habitants](sobriete_m11.md). H6 à population et horizon identiques reste ouvert. |
| F1 | Vérifié, effet nul | [Recherche mémoire et provenance](memoire_m05.md), [audit des prompts](audit_memoire_m13.md), [ablation sur cinq graines](experiment_rag_m12.md) : aucun effet mesuré sur les retournements de récit ni sur la couverture. |
| F2 | Vérifié sur échantillon | [Seize requêtes annotées](memoire_m05.md), dont huit paraphrases fixées avant la mesure : aucune fuite ; BGE-M3 sur GPU en option, gain faible et mitigé sur ce petit corpus. |
| F3 | Documenté | [Architecture et décisions de stockage](architecture.md). |
| F4 | Vérifié | [Schémas et quarantaine](events_m03.md). |
| F5 | Vérifié | [Analyses reproductibles](experiment_hybrid_m12.md) et scripts `experiments/`. |
| F6 | Vérifié en pilote | [Lignée KPI vers événements](graphes_m09.md). |
