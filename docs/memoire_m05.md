# M05 · Mémoire et recherche à Corvale

La passerelle crée une mémoire par session. Avec le lanceur habituel, les données sont conservées dans `results/memory.sqlite3`. L'option `--memory-db` choisit un autre fichier. Chaque nouvelle simulation reçoit un identifiant distinct. Les recherches sont limitées à cette session et à l'identité fournie par le moteur. L'inspecteur est une vue d'observation locale et affiche la mémoire du personnage sélectionné.

| Couche | Contenu |
|---|---|
| Travail | Réceptions datées du pas courant, conservées pour l'audit. |
| Épisodique | Réceptions individuelles consultables et utilisables par la règle de rappel. |
| Sémantique | Synthèse quotidienne des épisodes du jour écoulé, avec identifiants des sources. |
| Documentaire | Corpus fictif versionné avec dates de publication et sources. |
| Relations | Liens initiaux, enregistrés dans la mémoire privée de chaque habitant. |

Les paramètres du monde, les croyances des habitants et les documents publics vivent dans des structures distinctes. Les souvenirs privés exigent une réception datée. La sélection SQL impose le périmètre du run, le propriétaire, la date de disponibilité et la date de réception avant le classement. Le corpus public peut être recherché dès sa publication. L'identifiant de source d'une réception désigne l'événement de la session interactive. Les synthèses conservent ces identifiants et les épisodes restent en base.

Le classement associe correspondance lexicale FTS5, similarité cosinus, fiabilité et récence. J'ai choisi l'encodeur local `corvale-concepts-v1`, un vecteur creux déterministe fondé sur les termes et un petit lexique du scénario. Par exemple, « eau » et « puits » partagent une dimension. L'indexation et la recherche tournent sur CPU. La couverture sémantique dépend du lexique et devra être réévaluée avec les formulations libres de M06.

Sur le PC de qualification, 100 recherches dans une base SQLite en mémoire de 245 entrées ont pris 1,034 ms en médiane et 1,244 ms au 95ᵉ percentile. Chaque recherche avait 125 entrées visibles, dont le corpus public. Le relevé couvre la sélection, le classement et la lecture des résultats. La latence sur disque sous charge reste à mesurer.

## Évaluation des sources

Les huit requêtes annotées et leurs documents attendus sont dans `data/corpus/questions.json`. J'ai comparé les résultats aux jugements de pertinence de ce jeu. Sur les huit sources renvoyées, cinq répondent à la question. **Précision agrégée 5/8, rappel 5/5, aucune source interdite sur huit requêtes.** Le moteur remonte aussi une consigne d'hygiène trop générale sur deux recherches de bulletin et un souvenir d'archives à cause du mot « marché ». Le jeu couvre le bulletin avant et après sa publication, une mémoire non encore reçue et le souvenir privé d'un autre habitant. Cette évaluation porte sur un petit jeu interne.

Le test de rappel enregistre un échange privé à 8 h, ferme puis rouvre SQLite et relance une décision à 56 h. Le commerçant réduit ses déplacements en rappelant l'échange reçu deux jours plus tôt. L'inspecteur affiche le titre, la source et l'heure simulée. Les scénarios hors interface conservent leur baseline à règles M02. La mémoire enrichit la session interactive.

Lancer les vérifications avec `python -B -m unittest discover -s tests -p test_temporal_retrieval.py -v`. M06 raccordera cette recherche aux décisions des modèles génératifs locaux.


## Embeddings neuronaux (15 novembre 2026)

Jusqu’ici, la composante « sémantique » de la recherche était un vecteur de concepts écrit à la main (`corvale-concepts-v1`), et non un modèle d’embeddings. BGE-M3 (`ggml-org/bge-m3-Q8_0-GGUF`, révision `9eba04c`, fichier `bge-m3-q8_0.gguf`, 634,6 Mo, licence MIT, SHA-256 vérifié) est désormais servi sur le GPU par llama.cpp CUDA en mode embedding (port 18910, vecteurs de dimension 1024, environ 20 ms par phrase).

La recherche reste filtrée par le temps et par le propriétaire avant tout calcul. Les vecteurs des souvenirs autorisés sont calculés à la demande et mis en cache dans `memory_vectors`. Le score sémantique combine à parts égales le vecteur de concepts et un score neuronal relatif aux candidats (0 à la moyenne, 1 au meilleur). Sans serveur d’embeddings, ou s’il ne répond pas, la recherche revient exactement à la version lexicale et conceptuelle. L’option est activée par `--embeddings URL` sur la passerelle ; le jeu la lance quand un modèle décide pour les habitants. La baseline à règles et le rejeu M10 n’en dépendent pas.

### Évaluation

Huit paraphrases (`data/corpus/questions_paraphrases.json`) ont été fixées avant la mesure, en évitant les mots des documents. `python -B -m experiments.rag_embeddings` compare les deux versions sur les seize questions.

| Version | Questions d’origine : attendu retrouvé, premier pertinent | Paraphrases : attendu retrouvé, premier pertinent | Sources interdites ou futures |
|---|---|---|---|
| Vecteur de concepts | 5/5, 5/5 | 6/6, 3/6 | 0 |
| Concepts + BGE-M3 | 5/5, 4/5 | 6/6, 4/6 | 0 |

Un premier réglage, avec un seuil absolu de similarité à 0,5, faisait nettement moins bien (3/5 et 5/6 retrouvés) : pour une requête courte comme « eau », toutes les similarités BGE-M3 tombent entre 0,19 et 0,36. Le score relatif et la combinaison avec les concepts ont été choisis après avoir vu ce résultat ; la comparaison ci-dessus est donc exploratoire. Sur ce corpus de cinq documents, le gain est faible et mitigé : un premier résultat pertinent de plus sur les paraphrases, un de moins sur les questions d’origine (« eau » place l’ancienne épidémie avant la rumeur du puits), et davantage de sources secondaires renvoyées. BGE-M3 ne connaît pas les associations propres à Corvale, comme l’eau et le puits, que le vecteur de concepts encode.
