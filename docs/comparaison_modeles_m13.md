# M13 · Comparaison sur trois contextes annotés

Les trois cas de `configs/scenarios/decisions_m07.json` ont été présentés aux règles, à Gemma 3 1B et à Gemma 3 4B. Les deux modèles ont reçu le même contexte observable et les mêmes actions candidates pour chaque cas. La ligne hybride réutilise la réponse du 1B pour les cas commerçant et celle du 4B pour le parent. Elle représente cette affectation, sans appel supplémentaire.

| Politique | Réponses valides | Accord avec l'annotation | Latence médiane | Tokens moyens par cas |
| --- | ---: | ---: | ---: | ---: |
| Règles | 3/3 | 2/3 | 0,015 ms | 0 |
| Gemma 1B | 3/3 | 2/3 | 1 204 ms | 164 |
| Gemma 4B | 3/3 | 2/3 | 2 798 ms | 166 |
| Hybride | 3/3 | 2/3 | 1 205 ms | 165 |

Les trois politiques utilisant Gemma suivent l'annotation sur les mêmes deux cas. Les règles suivent l'annotation sur deux cas différents. L'annotation est une référence du scénario fictif. Elle ne constitue pas une mesure générale de qualité. Les latences sont celles d'un seul passage par cas avec les serveurs déjà chargés. Les appels des deux modèles ont été exécutés l'un après l'autre. Le coût énergétique n'a pas été mesuré pour ces appels.

Pour reproduire l'essai, démarrer les deux serveurs locaux puis exécuter `python -B -m experiments.compare_models`. Le dossier `results/m13-models` doit être nouveau. Les résultats bruts sont dans `comparison.csv`. Les réponses et les temps peuvent varier.
