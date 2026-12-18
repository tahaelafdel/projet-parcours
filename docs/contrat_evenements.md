# M03 · Événements, stockage et reprise

La baseline peut écrire un journal SQLite en parallèle de ses fichiers CSV et JSONL. À chaque pas, une seule transaction enregistre l'état courant, les événements validés, les décisions, les messages reçus, les snapshots arrivés à échéance et les lignes de l'outbox. Un processus séparé publie l'outbox et marque les lignes après acquittement Kafka. Une coupure du broker laisse les lignes en attente et le moteur continue tant que SQLite peut écrire.

## Contrats et ordre

Les schémas `schemas/event-v1.json` et `schemas/invalid-v1.json` utilisent JSON Schema 2020-12. Le premier définit le format des huit types publiés par le moteur. Un événement porte `schema_version`, `event_id`, `run_id`, `seq`, `type`, `simulated_at` en secondes, `processed_at` en UTC et `payload`. L'agent et l'identifiant causal sont présents selon le type et la source disponible. Les changements de croyance issus d'un message et les transitions issues d'une exposition pointent vers l'événement qui les précède. Les décisions conservent le temps observé, la version du monde, le fournisseur, le modèle, les identifiants mémoire et les mesures d'inférence. À règles, le modèle est nul et les compteurs d'inférence sont à zéro. [JSON Schema 2020-12](https://json-schema.org/draft/2020-12).

| Topic | Contenu |
|---|---|
| `fievre.events` | Déplacement, contact, exposition, état de santé, message et changement de croyance. |
| `fievre.decisions` | Une décision appliquée par agent à chaque rendez-vous de décision. |
| `fievre.metrics` | Comptage S/E/I/R à l'état initial puis une fois par pas. |
| `fievre.invalid` | Motif, adresse Kafka d'origine, empreinte et extrait brut limité à 4 Kio. |

Un contact produit un événement par paire et par pas. Ce détail permet d'auditer une exposition. Les mesures agrègent chaque pas pour éviter de recalculer la courbe à partir de chaque contact. Chaque topic du broker local possède une partition, un facteur de réplication de 1 et une rétention de sept jours. La clé des flux de simulation est `run_id`. Kafka ordonne les messages dans chaque partition. Pour reconstituer l'ordre entre topics, lire `seq` dans SQLite. `event_id = run_id:seq` reste stable lors des renvois. Les messages invalides sont identifiés par leur topic, partition et offset d'origine.

Lancer **un seul publieur par fichier SQLite**. Le publieur traite les lignes par ordre d'insertion. Un arrêt entre l'acquittement Kafka et le marquage SQLite peut renvoyer le lot. Côté consommateur, l'insertion dans `inbox` et l'incrément du compteur ont lieu dans la même transaction. L'offset est acquitté ensuite. Une livraison identique laisse le compteur inchangé. Un identifiant réutilisé avec un contenu différent, un schéma inconnu ou un message vide entre en quarantaine. Un avertissement est journalisé et la quarantaine est publiée par la même outbox. Le consommateur lit les trois flux de simulation pour éviter de réingérer ses alertes.

## Accès et rétention

| Données | Emplacement et accès | Rétention et latence |
|---|---|---|
| État courant et index des runs | `runs`, par `run_id`. État des résidents, horloge, dernier numéro de séquence, configuration résolue, graine et empreintes de versions. | Dernier pas validé, lecture directe. |
| Historique | `events` et `decisions`, indexés par run et séquence. `snapshots` à l'initialisation puis chaque jour simulé. | Conservation locale jusqu'à l'archivage ou la suppression du fichier du run. |
| Corpus et mémoire | `documents`, par run, propriétaire et date de disponibilité. Le bulletin public et les réceptions individuelles alimentent la table. | Conservation avec le run. M05 définit le retrieval et ses filtres. |
| Publication et réception | `outbox`, `inbox`, `projection_counts` et `quarantine`. | Les acquittements restent consultables en SQLite. En mode suivi, une outbox vide est relue toutes les 200 ms. |

La reconstruction charge un snapshot puis applique les événements suivants dans l'ordre. Elle compare le résultat à l'état courant persistant et signale un écart ou une rupture de séquence. Le broker de développement utilise un nœud unique. La qualification couvre les coupures de service et les arrêts de processus. La réplication de production, le rejeu visuel et le redémarrage automatique d'un moteur interrompu relèvent de travaux ultérieurs.

Le passage à 20 habitants produit 5 310 événements, dont 560 décisions et 337 mesures, avec 15 snapshots et 24 documents. La base source occupe environ 6,9 Mio avec le journal, l'état, les snapshots et l'outbox. La taille varie principalement avec le nombre de paires en contact. La latence du flux sous charge sera mesurée avec les indicateurs de M08 et M13.

## Lancer le flux

Depuis la racine, avec Python du projet et `docker compose up -d --wait kafka` exécuté, initialiser les topics puis lancer la baseline vers un dossier de sortie neuf.

```text
python -B -m backend.events init-topics
python -B -m backend baseline --population 20 --database results/m03-source.sqlite3 --output results/m03-run
python -B -m backend.events publish --database results/m03-source.sqlite3
python -B -m backend.events consume --database results/m03-projection.sqlite3 --group m03-demo --seconds 10
python -B -m backend.events publish --database results/m03-projection.sqlite3
python -B -m backend.events restore --database results/m03-source.sqlite3 --run-id RUN_ID --from-start
```

Remplacer `RUN_ID` par l'identifiant du résumé. Pour la publication continue, lancer `publish --follow` dans un terminal séparé. Après une interruption du consommateur, réutiliser le même groupe et le même fichier de projection. Pour reconstruire la projection depuis Kafka, utiliser un nouveau groupe et un nouveau fichier, pendant la durée de rétention du broker.

Le test complet `python -B -m tests.kafka_m03 results/m03-verification` utilise un broker Compose distinct sur le port 19093. Il crée et nettoie ses propres ressources. Le 13 novembre 2026, le moteur a terminé avec les 5 310 événements en attente pendant l'arrêt du broker. Après le redémarrage, un processus producteur a quitté après l'acquittement de 50 messages et avant leur marquage dans SQLite. Le renvoi a donné 5 310 applications uniques, 50 doublons écartés et un message invalide isolé dans `fievre.invalid`. Le consommateur redémarré avec le même groupe n'a rien retraité. L'état final a été reconstruit à partir du snapshot initial et des 5 310 événements. [Relevé de qualification](historique/verification_m03.json).


## Schéma v2 (16 novembre 2026)

`schemas/event-v2.json` étend le schéma v1 pour la partie en direct. Il ajoute le texte des messages rédigés (`message.text`), l’origine d’un changement de croyance décidé par un modèle (`belief.origin`), la raison et l’auteur d’une décision (`decision.reason`, `decision.decided_by`) et les indicateurs d’émergence dans les métriques (`consensus`, `accuracy`, `precautions`, `district_gap`, `emergence`, `emergence_day`, `contacts`, `contacts_per_day`). Le champ `schema_version` choisit le validateur : un événement v1 qui porterait un champ v2 est refusé, et un événement non conforme part en quarantaine comme avant. Le moteur à règles d’origine publie toujours en v1 ; le pont Kafka de la passerelle publie en v2.

## Partie en direct par Kafka

Avec `python -B -m backend.api --kafka 127.0.0.1:19092` (option **Flux Kafka** du jeu), chaque événement de la partie suit la chaîne suivante : simulation → outbox SQLite → Kafka (`fievre.events`, `fievre.decisions`, `fievre.metrics`) → consommateur → projection SQLite → flux `/kpi/{run_id}` → Godot. La barre d’état du jeu affiche alors les indicateurs lus dans la projection, le nombre d’événements publiés et projetés et le décalage entre l’enregistrement d’une métrique et sa projection (75 à 110 ms dans les essais à 40 habitants). L’état des habitants et la carte passent toujours par le flux direct `/stream` : Kafka porte les événements et les indicateurs, pas le rendu. Code : `backend/api/kafka_bridge.py`. Vérification : `VerifyJeu.gd -- kafka` et `tests/test_pont_kafka.py`.
