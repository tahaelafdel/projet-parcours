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

## OpenJEV pour les décisions des habitants

Le menu **Nouvelle simulation** propose quatre politiques de décision : règles seulement, OpenJEV pour 30 % des habitants, OpenJEV pour tous les habitants, ou le pilote Gemma à deux habitants. Avec OpenJEV, le jeu démarre d’abord le serveur Open-Jev 2B sur le GPU (port 8791), attend qu’il soit prêt (environ 30 s), puis lance la passerelle avec `--openjev open-jev --openjev-agents N`. Un serveur déjà actif sur ce port est réutilisé et n’est pas arrêté en quittant.

À chaque heure de décision, la passerelle interroge OpenJEV pour chaque habitant qui lui est confié, un par un, avec le contexte filtré par le temps et jusqu’à trois souvenirs. Le validateur du moteur contrôle chaque proposition : une action impossible laisse la décision aux règles. Les habitants confiés à OpenJEV portent un losange cyan au-dessus de la tête, et l’inspecteur affiche « Décidé par OpenJEV » avec la raison « Maximum du score OpenJEV ».

Coût mesuré : environ 0,45 s par décision, sans gain en parallèle. Avec 60 habitants, une vague complète prend environ 27 s, pendant lesquelles la ville attend en mode synchrone. Avec 30 %, environ 8 s.

Le dossier OpenJEV (`openjev-src`, `openjev-venv`, `openjev-checkpoint-local`) se règle dans **Paramètres › Simulation** ou par `FIEVRE_OPENJEV`. Par défaut, le jeu le cherche dans `../../work` depuis la racine du projet.

Vérification (`VerifyGame3D.gd -- openjev`, 40 habitants, 12 confiés à OpenJEV) : 3 réussites sur 3. À la première vague, 10 puis 12 puis 12 décisions OpenJEV ont été appliquées ; les autres ont été refusées par le validateur et remplacées par les règles. [Capture](jeu3d_openjev.png).


## Modèles génératifs sur GPU

Le décideur peut aussi être l’un des cinq modèles génératifs servis sur le GPU par llama.cpp CUDA. Détails, comparaison et vérification : [modèles sur GPU](../modeles_gpu.md).


## Flux Kafka et messages dans le jeu

L’option **Flux Kafka** de « Nouvelle simulation » fait passer les événements de la partie par Kafka ; le jeu démarre le conteneur Kafka du projet avec Docker si le port 19092 est fermé. La barre d’état affiche alors les indicateurs lus depuis la projection Kafka, avec les compteurs et le décalage ([détail](../contrat_evenements.md)). L’inspecteur montre le texte des messages rédigés par un habitant, la cause que le moteur y a lue, les messages reçus tels qu’ils ont été écrits et les sorties de rôle détectées ([autonomie](../autonomie.md)). L’écran de fin est vérifié sur une partie complète de 14 jours (`VerifyGame3D.gd -- fin`).


## OpenJEV et modèle rédacteur

Avec OpenJEV comme décideur, le menu propose un modèle local pour la rédaction : OpenJEV choisit l’action et le modèle local écrit la raison, la croyance, le message et le lieu. Le jeu démarre OpenJEV, puis le modèle rédacteur, puis la passerelle. [Détail](../autonomie.md).
