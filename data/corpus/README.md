# Corpus fictif de Corvale

Tout ce corpus est inventé pour la simulation : ville, personnes, institutions et cause de la fièvre. Il ne décrit aucune épidémie réelle.

## `corvale.json` : les documents du monde

Cinq documents publics (`scope: public_fictif`). Chacun a une source, un degré de confiance et une heure de disponibilité. La mémoire d'un habitant ne peut retrouver un document qu'après cette heure ; avant, la requête SQL l'exclut ([mémoire](../../docs/memoire_m05.md)).

| Id | Titre | Disponible à | Source | Confiance |
|---|---|---|---|---|
| `hygiene` | Consignes d'hygiène | 0 h | dispensaire | 0,80 |
| `ancien` | Souvenir de l'ancienne épidémie | 0 h | archives municipales | 0,55 |
| `rumeur` | Rumeur du quartier bas (le puits) | 32 h | voisinage | 0,25 |
| `conseil` | Décision du conseil | 56 h | conseil municipal | 0,85 |
| `bulletin` | Bulletin du dispensaire (contacts rapprochés) | 81 h | dispensaire | 0,90 |

Les deux récits concurrents sont le bulletin (la vraie cause dans le jeu : les contacts rapprochés) et la rumeur (le puits). Les messages échangés entre habitants pendant une partie s'ajoutent à la mémoire de chacun ; ils sont enregistrés par run dans SQLite, pas dans ce dossier.

## `questions.json` et `questions_paraphrases.json` : l'évaluation de la mémoire

Huit requêtes annotées avec les documents attendus, puis des paraphrases des mêmes questions. Elles servent à mesurer la recherche dans les souvenirs : précision 5/8, rappel 5/5, aucune source interdite ou future renvoyée ([résultats](../../docs/memoire_m05.md)).

Le scénario qui utilise ce corpus est `configs/scenarios/corvale.yaml`.
