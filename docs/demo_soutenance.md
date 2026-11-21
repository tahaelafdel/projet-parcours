# Préparation de la démonstration

## Vérifier le matériel et les fichiers

Utiliser le projet avec Python 3.11 ou 3.12, Godot 4.4.1 et les dépendances de `requirements.lock`. Les exemples ci-dessous supposent la racine du projet comme dossier courant. Les deux serveurs Gemma 1B et 4B utilisent les ports locaux 18891 et 18892. Leurs poids et paramètres figurent dans [le guide des modèles](modeles_m06.md). L'archive de secours `Corvale_M10.jsonl` se trouve à côté du dossier du dépôt dans les livrables actuels.

## Jeu 3D

Lancer `godot --path apps/godot`. Dans le menu, choisir **Nouvelle simulation**, régler 60 habitants et la graine 4207, puis **Lancer la simulation** : le jeu démarre lui-même la passerelle. Appuyer sur Espace pour lancer l’horloge, cliquer sur un commerçant du quartier bas, injecter la rumeur, puis montrer l’inspecteur, la courbe, le cycle jour et nuit et la caméra cinématique (C). En secours, revenir au menu (Échap › Menu principal) et choisir **Rejouer une archive** avec `Corvale_M10.jsonl`.

## Ville et intervention (vue analytique 2D)

Dans un terminal, lancer `python -B -m backend.api`. Dans un autre, lancer `godot --path apps/godot res://Main.tscn`. La simulation démarre en pause. Sélectionner un habitant de quartier bas, injecter une rumeur et démarrer l'horloge. Montrer la carte, les courbes et les messages dans l'inspecteur. Le [guide Godot](visualisation_m04.md) détaille les commandes et les symboles.

## Modèles et modes de temps

Démarrer les serveurs Gemma selon [le guide des modèles](modeles_m06.md). Fermer la passerelle précédente puis lancer `python -B -m backend.api --local-models --config configs/runs/baseline.yaml`. Le mode est lu à partir du champ `mode` du fichier YAML. Pour passer de `sync` à `async`, créer une copie dans `configs/runs/`, modifier ce champ et redémarrer la passerelle avec `--config` pointant vers cette copie. La bascule change de session. L'interface ne bascule pas le mode d'un run en cours.

Le pilote interactif utilise deux profils et trois tentatives au maximum. L'état et les compteurs sont consultables à l'adresse locale `http://127.0.0.1:8765/causality`. Les comparaisons expérimentales complètes utilisent un lanceur distinct décrit dans [M12](experiment_hybrid_m12.md).

## Secours

Arrêter la passerelle, puis lancer `python -B -m backend.api --replay data/replays/Corvale_M10.jsonl` et rouvrir Godot. Démarrer la lecture. Les interventions sur le scénario sont désactivées. Le [guide de rejeu](rejeu_m10.md) explique la vérification du sceau.

Pour montrer la reprise Kafka et le repli sans modèle, utiliser les résultats de [l'essai automatisé d'incident](soutenance_incident.md). Avant une soutenance réelle, répéter ces étapes avec les fichiers et exécutables du poste prévu.

## Répétition du 15 novembre 2026

Répétition automatisée sur le poste de développement (Godot 4.4.1, Python 3.12, RTX 5060), avec les scripts de vérification Godot.

| Étape | Résultat |
| --- | --- |
| Direct à règles : passerelle, Godot, inspection d'un habitant, rumeur injectée, reconnexion | Réussi (`M04_GODOT_OK`, pas 10). [Capture](demo_m14_direct.png) |
| Direct avec Gemma 1B et 4B (`--local-models`) | Réussi (3 décisions acceptées dans `/causality`). Un premier essai s'était bloqué : voir ci-dessous. |
| Secours : rejeu de `Corvale_M10.jsonl` dans Godot | Réussi (`M10_GODOT_OK`, pas 2). |

La vérification M04 en lecture attend la rumeur manuelle de l'enregistrement M04. Elle échoue logiquement sur l'archive M10, qui n'en contient pas, et ne constitue pas un défaut du rejeu. La bascule sync/async et l'annonce du bulletin n'ont pas été rejouées. Cette répétition est automatisée : la démonstration manuelle devant le jury, sur le poste prévu, reste à faire. Diagnostic du blocage. Le blocage a été reproduit 2 fois sur 23 essais instrumentés avec fenêtre, et 0 fois sur 5 essais sans fenêtre ni capture. Les traces montrent que le client Godot continuait à recevoir l'instantané puis les deltas après la reconnexion : l'application de démonstration ne s'était pas figée. C'est le script de vérification qui restait bloqué sur `RenderingServer.frame_post_draw`, attendu avant d'écrire la capture : ce signal n'est jamais émis si la fenêtre n'est pas dessinée (fenêtre masquée ou réduite). L'attente est désormais bornée dans `VerifyM04.gd` et échoue avec « Rendu de la capture absent » au lieu de bloquer. Le défaut ne concerne ni la passerelle ni les modèles, et pas la démonstration manuelle. Trois essais avec fenêtre ont réussi après correction.
