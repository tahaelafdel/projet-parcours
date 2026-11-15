# Corvale 3D · Jeu sans joueur

Plan fixé le 15 novembre 2026. Le client Godot devient un jeu de simulation en 3D à zéro joueur : on règle une partie, on la lance, puis on observe Corvale vivre. Le moteur Python reste la seule source de vérité. Godot affiche, inspecte et envoie les interventions déjà prévues (bulletin, rumeur, fermeture du marché, pause, vitesse).

## Parcours

1. **Menu principal**, sur fond de Corvale en 3D vue par une caméra lente : Nouvelle simulation, Rejouer une archive, Se connecter à une passerelle, Paramètres, À propos, Quitter.
2. **Nouvelle simulation** : population (20 à 120), graine, mode temporel (synchrone ou asynchrone), modèles locaux Gemma (activés ou non), enregistrement d’un journal rejouable.
3. **Chargement** : Godot lance lui-même la passerelle Python avec ces paramètres, attend le premier état et affiche le journal de démarrage en cas d’échec.
4. **Partie** : ville en 3D (deux quartiers, maisons, marché, école, atelier, dispensaire, puits, conseil, rivière et pont), habitants animés qui suivent les routes, couleurs SEIR, cycle jour et nuit calé sur l’heure simulée, impulsions visuelles pour les messages, croyances et expositions.
5. **Interface en partie** : barre d’état (jour, heure, S, E, I, R, consensus, exactitude), commandes, inspecteur de l’habitant cliqué, courbe épidémique, fil d’événements, aide des touches, interface masquable pour le mode cinéma.
6. **Menu pause** (Échap) : reprendre, paramètres, menu principal, quitter. La simulation est mise en pause pendant le menu.
7. **Fin de partie** : bilan (état final SEIR, consensus, émergence), relancer ou revenir au menu.

## Paramètres

- Graphismes : plein écran, synchronisation verticale, anticrénelage, ombres, échelle de rendu, limite d’images par seconde.
- Interface : échelle, étiquettes des lieux, liens de contact et de relais, aide des touches.
- Caméra : sensibilité, sens du zoom, caméra cinématique automatique.
- Simulation : interpréteur Python, dossier du projet, port de la passerelle, archive de secours par défaut.

Les réglages sont enregistrés dans `user://reglages.cfg`.

## Contraintes

- Aucun téléchargement de ressources : toute la ville est construite à partir de formes Godot et de la carte transmise par la passerelle.
- Renderer de compatibilité conservé pour fonctionner sur des machines modestes.
- L’ancienne vue analytique 2D (`Main.tscn`) et ses scripts de vérification restent intacts.
- La passerelle accepte `--population`, `--seed` et `--mode` pour remplacer les valeurs du fichier de run sans le modifier.

## Vérification

`VerifyGame3D.gd` charge le menu, vérifie l’enregistrement des paramètres, démarre une partie, contrôle la ville, les habitants, la sélection, une intervention, le menu pause et la capture d’écran. Les vérifications M04 à M10 doivent continuer à passer.

## Résultats du 15 novembre 2026

- `VerifyGame3D.gd -- launch` : 6 réussites sur 6 (5 sans fenêtre, 1 avec fenêtre et capture) après correction. Le jeu lance la passerelle avec 40 habitants et la graine 7301, construit la ville, sélectionne un habitant, injecte la rumeur, fait avancer l’horloge, met en pause par le menu puis reprend. Aucun processus Python ne reste ouvert ensuite.
- `VerifyGame3D.gd -- replay` : réussi sur `Corvale_M10.jsonl` (60 habitants).
- Un échec intermittent a été trouvé puis corrigé : une commande envoyée pendant qu’une autre attendait sa réponse était abandonnée, ce qui pouvait laisser la simulation en pause après la fermeture du menu. Les commandes sont désormais mises en file.
- Les vérifications M04 et M10 de la vue 2D passent toujours, ainsi que les tests Python (dont `tests/test_overrides_jeu.py`).
- Non vérifié automatiquement : l’écran de fin de partie (il exige une simulation complète de 14 jours), le plein écran et le mode avec modèles Gemma depuis le menu.

Captures : [menu](jeu3d_menu.png), [partie de jour](jeu3d_partie.png), [partie de nuit avec suivi d’un habitant](jeu3d_nuit.png).
