# Préparation de la démonstration

## Vérifier le matériel et les fichiers

Utiliser le projet avec Python 3.11 ou 3.12, Godot 4.4.1 et les dépendances de `requirements.lock`. Les exemples ci-dessous supposent la racine du projet comme dossier courant. Les deux serveurs Gemma 1B et 4B utilisent les ports locaux 18891 et 18892. Leurs poids et paramètres figurent dans [le guide des modèles](modeles_m06.md). L'archive de secours `Corvale_M10.jsonl` se trouve à côté du dossier du dépôt dans les livrables actuels.

## Ville et intervention

Dans un terminal, lancer `python -B -m backend.api`. Dans un autre, lancer `godot --path apps/godot`. La simulation démarre en pause. Sélectionner un habitant de quartier bas, injecter une rumeur et démarrer l'horloge. Montrer la carte, les courbes et les messages dans l'inspecteur. Le [guide Godot](visualisation_m04.md) détaille les commandes et les symboles.

## Modèles et modes de temps

Démarrer les serveurs Gemma selon [le guide des modèles](modeles_m06.md). Fermer la passerelle précédente puis lancer `python -B -m backend.api --local-models --config configs/runs/baseline.yaml`. Le mode est lu à partir du champ `mode` du fichier YAML. Pour passer de `sync` à `async`, créer une copie dans `configs/runs/`, modifier ce champ et redémarrer la passerelle avec `--config` pointant vers cette copie. La bascule change de session. L'interface ne bascule pas le mode d'un run en cours.

Le pilote interactif utilise deux profils et trois tentatives au maximum. L'état et les compteurs sont consultables à l'adresse locale `http://127.0.0.1:8765/causality`. Les comparaisons expérimentales complètes utilisent un lanceur distinct décrit dans [M12](experiment_hybrid_m12.md).

## Secours

Arrêter la passerelle, puis lancer `python -B -m backend.api --replay ../Corvale_M10.jsonl` et rouvrir Godot. Démarrer la lecture. Les interventions sur le scénario sont désactivées. Le [guide de rejeu](rejeu_m10.md) explique la vérification du sceau.

Pour montrer la reprise Kafka et le repli sans modèle, utiliser les résultats de [l'essai automatisé d'incident](soutenance_incident.md). Avant une soutenance réelle, répéter ces étapes avec les fichiers et exécutables du poste prévu.
