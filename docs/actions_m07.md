# M07 · Validation des actions hybrides

Les règles, les réponses structurées des Gemma et l'adaptateur OpenJEV proposent des actions via `DecisionProvider.decide(context, allowed_actions)`. Le contexte contient le rôle, le lieu, l'intention, les faits accessibles et jusqu'à cinq souvenirs. Le pilote reprend la recherche RAG de M06. Python contrôle l'agent, la version du monde, la date observée, la permission et les préconditions juste avant l'application. Une action rejetée laisse la règle du pas s'appliquer. Chaque échec entraîne un repli immédiat, avec zéro nouvelle tentative.

| Action | Effet et rendu Godot |
|---|---|
| `FOLLOW_ROUTINE`, `OPEN_SHOP` | Routine du personnage. L'ouverture requiert un commerçant et un marché ouvert. |
| `REDUCE_CONTACTS` | Déplacements réduits, trait ambre sous l'agent. |
| `STAY_HOME`, `CLOSE_SHOP` | Rester au domicile, contour carré. La fermeture de boutique est réservée au commerçant. |
| `SEEK_CARE` | Déplacement vers le dispensaire ouvert, trait clair au-dessus de l'agent. |
| `NO_OP` | Conserver la décision à règles pour ce pas. |
| `GO_TO`, `SHARE_MESSAGE`, `IGNORE_MESSAGE` | Vocabulaire réservé. Ces actions ne sont pas proposées tant que leurs préconditions et paramètres ne sont pas implémentés. |

OpenJEV est désactivé par défaut. L'adaptateur local vérifie les candidats et la distribution renvoyée, puis choisit le score maximal. Il départage les égalités par ordre lexical. Les scores sont des valeurs de classement du modèle et ne décrivent pas la probabilité d'un comportement humain. La requête est limitée à 4 096 octets et à 25 secondes. Ces limites locales ne constituent pas une mesure de capacité du checkpoint. Le dépôt amont présente Open-Jev 2B comme le premier candidat à tester. Il exige son checkpoint, son chargeur et les poids Qwen de base épinglés. Les GGUF Gemma de FIÈVRE GRISE servent à la génération structurée. [Guide officiel Open-Jev](https://github.com/Zefan-Cai/Open-Jev#try-it).

## Qualification

Les trois décisions annotées figurent dans `configs/scenarios/decisions_m07.json`. Les règles ont produit trois actions valides et deux choix conformes aux annotations. Les Gemma ont produit trois propositions structurées conformes aux annotations dans le pilote. Deux actions finales sont passées par le validateur du moteur et ont été appliquées. Les scénarios de mesure sont proches mais les contextes ne sont pas strictement appariés. Les résultats ne permettent donc pas de comparer la qualité générale des politiques.

La sonde locale OpenJEV n'a pas reçu de réponse. La validation des scores et le repli ont été testés avec une réponse de contrat et un délai simulé. Les performances du modèle OpenJEV restent inconnues. Le choix de déploiement est **no-go provisoire**.

Les deux tâches de mesure réelle, le test du checkpoint léger et le benchmark comparatif à trois branches, restent ouvertes. Les tests du moteur couvrent l'observation future, une version périmée, une permission absente et l'ouverture d'un marché fermé. Les actions rejetées ne changent pas la décision à règles.

Le pilote a consommé 1 869 tokens. Les latences des trois appels sont de 4,19 s, 15,45 s et 3,90 s. Les trois décisions à règles ont chacune pris moins de 1 ms, hors inférence. [Trace Gemma](verification_m07_gemma.json) · [Relevé règles](verification_m07_regles.json).

## Comparaison sur des entrées identiques

`python -B -m backend.agents.benchmark_m07 --gemma` mesure les règles et les deux serveurs Gemma de M06. Ajouter `--openjev-model IDENTIFIANT` pour inclure OpenJEV sur ces mêmes contextes. Chaque ligne conserve le contexte, les candidats, le choix, la validation, la latence et les compteurs renvoyés par le fournisseur.

| Politique | Actions valides | Accord annoté | Latence observée | Tokens |
|---|---:|---:|---|---:|
| Règles | 3/3 | 2/3 | Moins de 1 ms par décision | 0 |
| Gemma structuré | 3/3 | 2/3 | 1,32 à 2,72 s | 536 |
| OpenJEV | À mesurer | À mesurer | À mesurer | À mesurer |

Les deux politiques mesurées s'écartent de l'annotation sur des cas différents. L'échantillon de trois décisions ne permet pas d'établir une différence générale. [Trace appariée](verification_m07_apparie.json).

Les fichiers du checkpoint Open-Jev 2B ont été récupérés à la révision `0c7aa498b1627be8da4acf34c863ff0ee0a92785`. Ses métadonnées déclarent un contexte de 4 096 tokens et la base Qwen3.5-2B à la révision `15852e8c16360a2fea060d615a32b45270f8a8fc`. Le fichier principal de cette base pèse 4,55 Go. Une lecture partielle a réussi. Le chargement du modèle complet et les mesures sur Corvale restent à effectuer. [Checkpoint](https://huggingface.co/ZefanCai/Open-Jev-2B/tree/0c7aa498b1627be8da4acf34c863ff0ee0a92785) · [Base épinglée](https://huggingface.co/Qwen/Qwen3.5-2B/tree/15852e8c16360a2fea060d615a32b45270f8a8fc).
