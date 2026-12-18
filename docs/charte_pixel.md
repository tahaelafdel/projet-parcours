# Affichage pixel art

Seul affichage du jeu depuis le 16 décembre 2026 (la vue 3D et la vue analytique 2D ont été retirées). La ville est dessinée à partir de l'état envoyé par la passerelle : le moteur Python reste la seule source de vérité.

![Partie en pixel art](pixel_partie.png)

## Contenu

- **Habitants** : 7 profils (soignante, commerçant, parent, sceptique, vulnérable, ouvrier, voisin), 64 px, 8 directions au repos et marche à 4 directions (6 images). Un halo coloré sous les pieds donne l'état de santé (S, E, I, R), un anneau l'action en cours, un losange cyan les habitants confiés à un modèle.
- **Lieux** : marché, école, atelier, dispensaire, conseil, puits ; maisons rangées en grille de part et d'autre de la route centrale ; arbres.
- **Sol** : tuiles route et herbe en 32 px.
- **Jour et nuit** : teinte de la scène selon l'heure simulée.
- **Interface** : `game/Hud.gd` (inspecteur, courbe, commandes), avec un thème pixel (angles droits, bordures épaisses, ombre dure).
- **Menu** : village animé en fond (caméra qui dérive, habitants qui flânent, lumière de fin de journée), titre pixel, les 7 profils en ligne, boutons qui apparaissent en fondu, police pixel `Corvale Pixel` (les lettres accentuées absentes retombent sur la police par défaut). ![Menu pixel](pixel_menu.png)
- **Cartes d'intervention** : le bouton « Interventions » (touche I) déploie les 3 cartes en éventail avec une animation ; jouer une carte (clic ou touches 1, 2, 3) l'envoie puis replie la main. Rumeur du puits, bulletin du dispensaire, fermeture du marché. Elles envoient les mêmes commandes que les boutons, qui sont masqués dans ce mode ; une carte grisée correspond à une action indisponible ou déjà faite (marché fermé).

## Scénario étendu

Habitants masqués (état `Masque`), pharmacie, centre de dépistage, icônes d'action, deux cartes de plus, calques Santé / Croyances / Modèles, bulle au survol et fiche de lieu : voir [actions étendues](actions_etendues.md).

## Palette Corvale (23 couleurs)

`#1b1f24 #2e3640 #4a5560 #6e7a82 #a4adb0 #d9dcd6` (gris), `#2f4a3a #476b4a #6f9a5a #9bc16c` (verts), `#4a3a2e #6e5640 #a07f58 #d2b184` (terres), `#b0413e` (infection), `#e0a23a` (ambre), `#3f7fb5 #8fc3d9` (eau), `#e8d8c0 #c79a76 #8a5a3c` (peaux), `#f2efe6` (blanc), `#7a4f8c` (violet).
Appliquée aux habitants et au tileset par génération ; les décors (générés sans palette imposée) ne la suivent que par la description.

## Fichiers

- `apps/godot/pixel/assets/` : images générées avec Pixellab (personnages, décors) ; `apps/godot/pixel/charte/` : tileset du sol.
- `PixelTown.gd` (ville), `PixelCamera.gd` (caméra 2D : glisser, molette, suivi), `PixelGame.gd` (partie), `PixelTheme.gd` (thème), `PixelAssets.gd` (chargement des images sans import).
- Vérification : `godot --path apps/godot --script res://VerifyPixel.gd -- launch|replay [CAPTURE.png]` (ville, 6 lieux, habitants, sélection au clic, rumeur, horloge, mouvement).

## Limites

- Les images sont produites par une IA : le style des bâtiments, plus détaillé que celui des habitants, ne suit pas strictement la palette.
- Pas de tuiles d'eau ni de caméra cinématique en mode pixel ; les routes sont posées sans autotuilage (bords en escalier).
- Quand la main est ouverte, les cartes couvrent une partie du quartier bas et la ligne d'aide ; la touche H masque l'interface et les cartes.
- La police pixel ne contient pas les lettres accentuées.

## Interface (16 décembre 2026)

Cadre des panneaux (`assets/interface/panneau.png`, étiré en 9 tranches par `PixelTheme.frame()`) et icônes des indicateurs (`assets/icones/ui_*.png` : consensus, exactitude, précautions, émergence, habitants, mode, modèle) générés avec Pixellab. La barre du haut affiche les indicateurs, l'état de l'émergence et une ligne « Paramètres du run » (habitants, mode, graine, décideurs, Kafka, mémoire). L'inspecteur est découpé en sections : croyance, décision et justification, mémoire.
