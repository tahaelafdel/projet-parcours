# M13 · Mesures de la baseline

Le script `python -B -m experiments.load_baseline results/NOUVEAU_DOSSIER` mesure trois populations avec la graine 4207 et 336 pas SEIR. Il utilise `psutil`, installé dans l'environnement d'observabilité M11. Chaque run écrit ses résultats et une base SQLite contenant les événements et l'outbox. Les durées comprennent le démarrage du processus, la simulation et les écritures locales. Le débit est le nombre d'événements de simulation divisé par cette durée.

| Habitants | Événements | Temps | Événements/s | Pic RSS échantillonné | Base SQLite |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 20 | 4 973 | 2,44 s | 2 037 | 38,11 Mio | 7,14 Mo |
| 60 | 21 797 | 9,62 s | 2 265 | 38,52 Mio | 28,82 Mo |
| 120 | 65 726 | 29,32 s | 2 242 | 39,18 Mio | 84,08 Mo |

Un seul passage par taille a été effectué sur le même poste. Le RSS cumule les processus Python observés toutes les 20 ms. Il peut manquer un pic bref et ne comprend pas la mémoire du cache disque. Les volumes sont ceux des bases fermées. Cette mesure concerne le moteur à règles et SQLite. Les mesures Kafka et Godot sont présentées ci-dessous.

Le scénario passe les deux tailles déjà qualifiées de 20 et 60 habitants et une taille supplémentaire de 120. Le nombre d'événements croît avec la population et les contacts possibles. La comparaison hybride et les effets d'un pic injecté restent ouverts.

## Publication Kafka et projection

Le 15 novembre 2026, les trois outbox ci-dessus ont été publiées sur un broker Kafka 4.4.0 local isolé, puis consommées et projetées dans SQLite. Un seul producteur et un seul consommateur ont été utilisés. Chaque test a livré exactement le nombre attendu de messages, sans doublon ni message invalide.

| Habitants | Messages | Publication | Projection | KPI reçus |
| ---: | ---: | ---: | ---: | ---: |
| 20 | 5 310 | 3 863 messages/s | 368 messages/s | 337 |
| 60 | 22 134 | 3 753 messages/s | 480 messages/s | 337 |
| 120 | 66 063 | 3 884 messages/s | 491 messages/s | 337 |

La publication et la projection ont été chronométrées successivement. Ces débits comprennent les acquittements et écritures SQLite. Ils décrivent un traitement par lots sur ce poste, avec un passage par taille.

Le délai entre la réception d'un lot Kafka et la projection de ses KPI donne une médiane et un 95ᵉ percentile de 311,5 / 537,6 ms à 20 habitants, 290,1 / 566,8 ms à 60 et 288,0 / 508,3 ms à 120. La réception est horodatée une fois par lot. Cette mesure inclut donc le temps passé à traiter les messages précédents du lot. Elle utilise le temps réel, tandis que les pas du scénario représentent des heures simulées. Elle ne couvre ni le délai initial dans Kafka ni la réception et l'affichage dans Godot. Le relevé M08 jusqu'à Godot a été effectué séparément et comprenait une attente de lancement.

Les scripts `experiments/kafka_load.py` et `experiments/kafka_timings.py` produisent les CSV depuis les outbox et les projections. Les tables de projection conservées permettent de recalculer les délais.

## Réception dans Godot pendant la projection

Le 15 novembre 2026, un second broker isolé a reçu les mêmes lots. Le consommateur, la passerelle et Godot 4.4.1 en mode headless étaient connectés avant la publication. Chaque run a livré les 337 KPI dans l'ordre à un composant graphique Godot. Les horodatages sont ceux de la machine locale.

| Habitants | Réception Kafka → Godot médiane / P95 | Projection → Godot médiane / P95 |
| ---: | ---: | ---: |
| 20 | 274 / 672 ms | 62 / 107 ms |
| 60 | 888 / 1 708 ms | 80 / 126 ms |
| 120 | 419 / 1 151 ms | 60 / 96 ms |

Les valeurs proviennent d'un seul passage par taille. La réception Kafka est datée par lot. Le relevé Godot est pris à la réception du message et ne mesure pas l'affichage à l'écran. Le scénario et les événements ont été générés avant la publication. Les délais depuis leur création ne sont donc pas ceux d'un run en direct. Les écarts entre populations peuvent inclure la variabilité du traitement par lots et la charge du poste.

Un premier essai a publié avant de confirmer la connexion Godot. Il a produit des médianes projection–réception de 8,4 s, 29,3 s et 123,6 s. Ces résultats décrivent une connexion tardive et ne figurent pas dans le tableau ci-dessus. Les nouveaux essais attendent explicitement le signal de connexion WebSocket. `experiments/analyze_godot.py` régénère les statistiques à partir des messages reçus.

## Temps de décision

Les journaux des cinq runs hybrides synchrones M12 contiennent 1 680 appels Gemma 1B et 840 appels Gemma 4B. Le temps entre soumission à l'ordonnanceur et fin de la réponse a une médiane et un P95 de 2 485 / 3 210 ms pour le 1B et de 4 876 / 5 789 ms pour le 4B. Les deux serveurs CPU étaient actifs en parallèle. Ces appels utilisent la version des prompts antérieure à la correction de confidentialité M13. Les durées dépendent des contextes et de la charge du poste.

## Événement vers indicateur projeté en temps réel

La simulation à règles, le publieur d'outbox et le consommateur Kafka ont fonctionné simultanément sur le poste. Pour chaque transaction de simulation, le script associe les événements enregistrés à l'indicateur de fin de pas enregistré à leur suite. Il calcule le temps entre `processed_at`, horodatage réel de l'enregistrement de l'événement, et `projected_at`, horodatage réel de projection de cet indicateur.

| Habitants | Événements | Médiane | P95 | Maximum |
| ---: | ---: | ---: | ---: | ---: |
| 20 | 4 973 | 7,72 s | 9,51 s | 9,60 s |
| 60 | 21 797 | 13,14 s | 17,25 s | 17,70 s |
| 120 | 65 726 | 30,14 s | 43,20 s | 45,01 s |

Chaque run comprend 337 indicateurs et tous les messages ont été projetés. Ces mesures incluent la file d'attente, la publication Kafka et la projection SQLite. Elles ne mesurent pas le rendu Godot et utilisent l'horloge réelle. Le temps simulé est enregistré séparément en secondes et avance d'une heure à chaque pas. Un seul passage a été réalisé par population, sans contrôle des autres activités du poste.

Une première tentative a perdu le premier KPI à cause d'une position Kafka résolue après le début de publication. Elle a été interrompue et conservée dans `results/m13-latency-live/20`. Le lanceur résout maintenant les positions avant le signal de disponibilité. Un pilote et les trois mesures finales ont ensuite livré tous leurs messages. Le script `experiments/analyze_live_latency.py` recalcule le tableau à partir des bases source et projection.

## Partie en direct par Kafka (18 novembre 2026)

Passerelle avec `--kafka`, partie à règles, vitesse ×4, 60 s de jeu puis 5 s d’arrêt, broker unique local.

| Population | Événements | Débit moyen | Décalage métrique → projection (médiane, max) | Projetés 5 s après l’arrêt |
|---|---|---|---|---|
| 40 | 11 099 | 185 événements/s | 42 ms, 333 ms | 11 099 (tout) |
| 120 | 34 784 | 580 événements/s | 1 195 ms, 9 201 ms | 25 754 (74 %) |

À 120 habitants, le consommateur (validation de schéma et écriture SQLite, un événement à la fois) devient le facteur limitant : il projette environ 430 événements par seconde, moins que ce que produit la simulation à vitesse ×4, et un retard s’accumule. La barre d’état affiche alors des indicateurs qui ont jusqu’à 9 s de retard sur la scène. Les contacts représentent l’essentiel du volume ; publier un agrégat de contacts par pas au lieu d’un événement par paire, ou écrire la projection par lots, sont les deux corrections possibles. Un seul passage par taille : la dispersion n’est pas mesurée.

## Coupure de Kafka pendant une partie

Arrêt du conteneur Kafka pendant environ 12 s au milieu d’une partie de 40 habitants. La simulation continue ; les événements s’accumulent dans l’outbox. À la reprise, la publication repart, le consommateur est recréé et, 30 s après, les événements publiés mais jamais projetés sont renvoyés. Résultat : 6 004 événements créés, 6 004 publiés, 6 004 projetés, 0 invalide, 500 renvoyés (perdus par le broker arrêté brutalement). Script : `work/kafka_coupure.py`, test unitaire de la réconciliation dans `tests/test_pont_kafka.py`.
