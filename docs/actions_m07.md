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

La sonde locale OpenJEV n'a pas reçu de réponse et aucun checkpoint n'a été trouvé dans les fichiers du projet et les archives de modèles fournies. La validation des scores et le repli ont été testés avec une réponse de contrat et un délai simulé. Les performances du modèle OpenJEV restent inconnues. Le choix de déploiement est **no-go provisoire**. Pour mesurer le service réel après installation, lancer `python -B -m backend.agents.benchmark_m07 --openjev-model IDENTIFIANT`. La référence à règles utilise la même commande sans l'option. Reprendre les mêmes contextes pour les trois adaptateurs avant une décision de déploiement.

Les deux tâches de mesure réelle, le test du checkpoint léger et le benchmark comparatif à trois branches, restent ouvertes. Les tests du moteur couvrent l'observation future, une version périmée, une permission absente et l'ouverture d'un marché fermé. Les actions rejetées ne changent pas la décision à règles.

Le pilote a consommé 1 869 tokens. Les latences des trois appels sont de 4,19 s, 15,45 s et 3,90 s. Les trois décisions à règles ont chacune pris moins de 1 ms, hors inférence. [Trace Gemma](verification_m07_gemma.json) · [Relevé règles](verification_m07_regles.json).
