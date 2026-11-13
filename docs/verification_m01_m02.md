# Vérification de M01 et M02

## M01 · Socle logiciel

Sur Windows, un clone neuf du bundle de contrôle a passé l'installation des versions Python verrouillées, Ruff, les tests et le démarrage vide à partir des commandes du README. Le test a utilisé Python 3.12 et les deux paquets préalablement téléchargés sur PyPI. La scène principale s'est ouverte avec Godot 4.4.1 stable en mode sans fenêtre et a émis `FIEVRE_GRISE_GODOT_OK`.

Le dépôt comprend `main`, une branche de travail et un registre local des quinze tickets. Le workflow GitHub Actions couvre Python 3.11 et 3.12 sur Windows et Linux. Ses commandes ont été exécutées localement sous Python 3.12. L'exécution distante dépend de l'hébergement du dépôt sur GitHub.

La configuration Ollama décrit le nom et le chemin de stockage des modèles. Les poids Gemma 3 1B et 4B ont été vérifiés et exécutés avec le moteur local llama.cpp lors de M00. La vérification de `/api/tags` avec un service Ollama reste à faire lors de son installation. Les résultats CPU et les limites du budget figurent dans [le relevé matériel](mesures_m00/README.md).

Le broker de développement suit le modèle Apache Kafka à nœud unique en mode KRaft, avec un port limité à la boucle locale. `docker compose config --quiet` a réussi. `docker compose up -d --wait kafka` a téléchargé l'image officielle et le conteneur a atteint l'état `Healthy` après le contrôle Kafka. [Configuration Apache Kafka 4.4.0](https://github.com/apache/kafka/blob/4.4.0/docker/examples/docker-compose-files/single-node/plaintext/docker-compose.yml).

## M02 · Baseline à règles

Un passage produit 337 points, du tick initial à la clôture du quatorzième jour. Les contacts correspondent aux paires présentes au même lieu pendant un pas simulé. Les mouvements consignent les itinéraires sur la carte. Les transitions sanitaires sont calculées à partir des états avant transition, puis datées à la fin du pas. Le SIR de contrôle utilise une population homogène et une fréquence de contacts constante. Il n'a pas de phase exposée et sa trajectoire spatiale reste au domicile.

Les passages de qualification ont utilisé la graine 4207 sur le PC documenté à M00. Les temps englobent le lancement Python et l'écriture des fichiers. Les mesures sont ponctuelles et ne constituent pas les répétitions de la campagne A/B.

| Modèle | Population | Pas | Événements | Pic I | Infections cumulées | Temps |
|---|---:|---:|---:|---:|---:|---:|
| SEIR spatial | 20 | 336 | 4 973 | 7 | 12 | 0,308 s |
| SEIR spatial | 60 | 336 | 21 797 | 19 | 39 | 0,452 s |
| SEIR spatial | 100 | 336 | 47 692 | 36 | 99 | 0,674 s |
| SIR homogène | 60 | 336 | 85 | 18 | 30 | 0,392 s |

Deux processus distincts avec la même graine et des valeurs différentes de `PYTHONHASHSEED` ont produit des journaux, courbes, trajectoires et résumés identiques octet pour octet. Les tests couvrent la conservation de la population, l'absence de transmission sans contact dans le modèle spatial, le passage SEIR et le contrôle SIR.

Pour les tailles autres que 60, les effectifs des profils sont recalculés par la méthode des plus forts restes. La carte garde ses lieux publics, ce qui change la densité de fréquentation. Le moteur à règles relaie la rumeur à un degré du sceptique, puis applique des réponses fixes aux annonces selon le profil et la confiance. Le journal local constitue la sortie de qualification de M02. M03 définit les contrats d'événements durables et leur transport Kafka.
