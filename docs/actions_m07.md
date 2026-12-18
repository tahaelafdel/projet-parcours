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

Le premier essai de sonde n'avait pas reçu de réponse, faute de chargeur et de PyTorch. OpenJEV 2B a ensuite été installé et servi localement (voir « Activation d'OpenJEV »). La validation des scores et le repli restent testés avec une réponse de contrat et un délai simulé.

Les deux tâches de mesure réelle, le test du checkpoint léger et le benchmark comparatif à trois branches, restent ouvertes. Les tests du moteur couvrent l'observation future, une version périmée, une permission absente et l'ouverture d'un marché fermé. Les actions rejetées ne changent pas la décision à règles.

Le pilote a consommé 1 869 tokens. Les latences des trois appels sont de 4,19 s, 15,45 s et 3,90 s. Les trois décisions à règles ont chacune pris moins de 1 ms, hors inférence. [Trace Gemma](historique/verification_m07_gemma.json) · [Relevé règles](historique/verification_m07_regles.json).

## Comparaison sur des entrées identiques

`python -B -m backend.agents.benchmark_m07 --gemma` mesure les règles et les deux serveurs Gemma de M06. Ajouter `--openjev-model IDENTIFIANT` pour inclure OpenJEV sur ces mêmes contextes. Chaque ligne conserve le contexte, les candidats, le choix, la validation, la latence et les compteurs renvoyés par le fournisseur.

| Politique | Actions valides | Accord annoté | Latence observée | Tokens |
|---|---:|---:|---|---:|
| Règles | 3/3 | 2/3 | Moins de 1 ms par décision | 0 |
| Gemma structuré | 3/3 | 2/3 | 1,32 à 2,72 s | 536 |
| OpenJEV 2B (GPU) | 3/3 | 2/3 | 0,88 à 0,89 s | non rapportés |

Les deux politiques mesurées s'écartent de l'annotation sur des cas différents. L'échantillon de trois décisions ne permet pas d'établir une différence générale. [Trace appariée](historique/verification_m07_apparie.json).

Les fichiers du checkpoint Open-Jev 2B ont été récupérés à la révision `0c7aa498b1627be8da4acf34c863ff0ee0a92785`. Ses métadonnées déclarent un contexte de 4 096 tokens et la base Qwen3.5-2B à la révision `15852e8c16360a2fea060d615a32b45270f8a8fc`. Le fichier principal de cette base pèse 4,55 Go. Une lecture partielle a réussi. Le chargement du modèle complet et les mesures sur Corvale restent à effectuer. [Checkpoint](https://huggingface.co/ZefanCai/Open-Jev-2B/tree/0c7aa498b1627be8da4acf34c863ff0ee0a92785) · [Base épinglée](https://huggingface.co/Qwen/Qwen3.5-2B/tree/15852e8c16360a2fea060d615a32b45270f8a8fc).


## Activation d'OpenJEV

Le dépôt Open-Jev est récupéré au commit épinglé `bd4118882f733574a3250a4b65fe4d884130c08b`. Un environnement virtuel dédié contient PyTorch 2.11.0 (CUDA 12.8), `transformers` 5.10.2 et `peft` 0.19.1. Les poids Qwen3.5-2B de la révision `15852e8c16360a2fea060d615a32b45270f8a8fc` ont été vérifiés par SHA-256 contre les métadonnées du dépôt Hugging Face. Seuls les petits fichiers de configuration et de tokenizer ont été téléchargés en plus. Le `model.json` d'une copie du checkpoint pointe vers ce dossier local. Le serveur démarre ainsi :

```text
python -m jev.server --checkpoint CHECKPOINT_LOCAL --device cuda:0 --max-length 4096 --batch-size 1 --no-prefix-cache
```

Il écoute sur le port 8791 et répond à l'alias `open-jev`. Passer cet identifiant à `--openjev-model`. Le premier appel prend environ 12 s (chargement), puis environ 1,3 s par appel dans la sonde et 0,89 s dans le benchmark. Les scores sont identiques entre appels répétés sur un même contexte.

## Résultat sur les trois cas annotés

Les trois politiques produisent chacune trois actions valides et deux accords avec l'annotation. Les règles et OpenJEV se trompent sur le même cas (commerçant, annotation « réduire les contacts », score 0,72 pour suivre la routine). Gemma se trompe sur un autre cas (commerçant, annotation « suivre la routine »). La latence d'OpenJEV a été mesurée sur le GPU RTX 5060 et celle des Gemma sur CPU : les durées ne sont pas comparables comme performances de modèles. Trois cas ne permettent pas de classer les politiques. [Trace complète](historique/verification_m07_openjev.json).

Décision de déploiement : OpenJEV reste optionnel et désactivé par défaut. Il fonctionne, mais il est limité aux actions du contrat de choix et ne figure dans aucune campagne M12. L'ablation OpenJEV reste donc à faire.
