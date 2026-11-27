# Corvale étendu : plusieurs modèles, OpenJEV en décideur final, actions étendues

Ajouté le 27 novembre 2026. Les scénarios `corvale`, `divisee` et `confiance` ne changent pas. Leurs événements sur 14 jours ont la même empreinte qu'avant ce travail (vérifié contre la version commitée). L'archive `Corvale_M10.jsonl` se rejoue toujours à l'identique.

## Scénario

- **Fichiers** : `configs/scenarios/corvale_etendu.yaml` (même base que `corvale_divisee`), lancé avec `configs/runs/etendu.yaml`.
- **Nouveaux lieux** : `pharmacie` (quartier bas, 8 h à 18 h, 15 masques par jour) et `centre_depistage` (quartier haut, 8 h à 17 h). Ils sont ajoutés à la carte par la clé `map_extra`.
- **Code** : tout ce qui suit est réservé au scénario étendu (`extended_actions` dans le scénario, `Baseline.extended`).

| Action proposée | Valeur moteur | Effet dans le moteur | Proposée quand |
|---|---|---|---|
| Suivre sa routine, réduire ses contacts, rester chez soi, aller au dispensaire | maintenir, reduire, isoler, dispensaire | inchangé | comme avant |
| Rentrer chez soi maintenant | rentrer | retour au domicile | l'habitant n'est pas chez lui |
| Garder ses distances | distance | intensité des contacts ×0,5 ; quitte un lieu où sont réunies 6 personnes ou plus | toujours |
| Se faire tester | tester | va au centre ; résultat seedé (infectieux 95 %, exposé 50 %, sinon négatif) ; mis en mémoire et dans les faits de l'habitant ; un positif connu s'isole 7 jours selon la règle | centre ouvert, pas de test depuis 24 h |
| Acheter un masque | masque | va à la pharmacie ; masque porté 72 h ; intensité ×0,6 si l'un des deux porte un masque, ×0,4 si les deux | pharmacie ouverte, stock disponible, pas de masque |
| Aider un voisin vulnérable | aider | se rend chez le voisin vulnérable (lien social existant) de 9 h à 18 h | l'habitant a un voisin vulnérable |
| Faire des courses | courses | va au marché | marché ouvert |

- **Règles des habitants non confiés à un modèle** :
  - positif connu → rester chez soi ;
  - malade grave → dispensaire (inchangé) ;
  - infectieux → se faire tester ;
  - vulnérable qui retient la cause « contacts rapprochés » → acheter un masque ;
  - voisin d'un vulnérable infectieux → l'aider.

  Sur 14 jours à règles (60 habitants, graine 4207) : 28 tests, 18 masques, 22 visites d'aide.
- **Interventions du joueur** (cartes 4 et 5) : « Distribuer des masques » (masques gratuits au marché pendant 24 h) et « Campagne de dépistage » (centre ouvert jour et nuit pendant 24 h).
- **Contrat d'événements v3** (`schemas/event-v3.json`) :
  - actions étendues dans `decision`, événements `test` (résultat) et `masque` (achat ou don, stock restant) ;
  - le pont Kafka publie en v3 pour ce scénario, en v2 pour les autres.

## Panel de modèles

- **Commande** : `python -B -m backend.api --config configs/runs/etendu.yaml --panel gemma3-1b:30,llama3.2-3b:20 --openjev open-jev`. Dans le jeu : « Qui décide › Panel : plusieurs modèles à la fois ».
- **Répartition** : de 1 à 3 modèles, chacun avec sa part de la population. Les groupes sont disjoints et répartis entre les profils (`panel_groups`). Le reste de la population suit les règles.
- **Rôle des modèles** : chaque modèle rédige pour ses habitants la raison, la croyance, le message et le lieu. Il propose aussi une action.
- **Rôle d'OpenJEV**, s'il est coché :
  - Il est un seul serveur, partagé, qui traite un appel à la fois.
  - Il reçoit les faits, les souvenirs retrouvés par la mémoire (RAG), le raisonnement rédigé et l'action envisagée.
  - Il note chaque action permise et choisit la meilleure.
  - La requête est réduite sous 4 096 octets, les souvenirs puis les messages étant coupés en premier.
- **Boucle** : un ordonnanceur par modèle (`panel_clock`).

## Preuves

Chaque décision de modèle porte un dossier `preuve`, visible dans l'inspecteur du jeu et écrit dans `results/parties/preuves-<session>.jsonl`. Il contient :
- le modèle rédacteur et le décideur ;
- le texte rédigé ;
- l'action proposée et si OpenJEV l'a suivie ;
- les souvenirs consultés ;
- les scores d'OpenJEV pour chaque action ;
- l'action retenue, le verdict du validateur et les latences de rédaction et de décision.

## Mesure réelle (27 novembre, RTX 5060 8 Go)

Configuration : panel Gemma 3 1B à 30 % + Llama 3.2 3B à 20 % + OpenJEV, 40 habitants, asynchrone, vitesse ×4.

- **Mémoire vidéo** :

  | Étape | Occupée |
  |---|---|
  | Au départ (affichage) | 2,0 Go |
  | + OpenJEV | 6,3 Go |
  | + Gemma 1B | 7,3 Go |
  | + Llama 3B | 7,5 Go |

  Llama 3B, lancé en dernier avec `--fit on`, n'a presque plus de place sur le GPU.
- **Latences médianes** :
  - rédaction : 1,7 s (Gemma 1B), 2,7 s (Llama 3B) ;
  - décision d'OpenJEV : 6 à 9 s, attente du verrou comprise.
- **Résultat** : les 7 décisions appliquées ont toutes été acceptées par le validateur. OpenJEV a suivi le rédacteur 7 fois sur 7. Il a noté en moyenne 8,3 actions candidates, avec 3 souvenirs consultés par décision.
- **Limite principale** : à vitesse ×4 en asynchrone, les 14 jours passent en environ 4 minutes. Comme OpenJEV traite un habitant à la fois, seules 7 décisions de modèle ont abouti. Pour voir les modèles décider souvent, il faut une vitesse ×1, de petites parts (10 à 20 % par modèle) ou le mode synchrone. Avec 18 habitants confiés, le mode synchrone fait attendre le monde environ 2 minutes à chaque heure de décision.

## Jeu (affichage pixel)

- **Menu** : choix du scénario, panel de 1 à 3 lignes (modèle et part), case « OpenJEV décide l'action finale », estimation de la mémoire vidéo.
- **Carte interactive** :
  - calques Santé / Croyances / Modèles avec légende ;
  - icône de l'action au-dessus des habitants ;
  - sprite masqué quand l'habitant porte un masque ;
  - bulle au survol (nom, action, qui décide) ;
  - fiche d'un lieu au clic (ouvert ou fermé, stock de masques, présents).
- **Cartes** : 5 cartes en scénario étendu (touches 1 à 5).
- **Images** : générées avec Pixellab, 104 générations, détail dans `apps/godot/pixel/assets/LISEZMOI_etendu.md`.
- **Vérification** : `godot --path apps/godot --script res://VerifyPixel.gd -- etendu [CAPTURE.png]`.

![Scénario étendu](pixel_etendu.png)

## Limites

- **Rentrer chez soi** : dans le moteur, l'effet est proche de « rester chez soi » jusqu'à la prochaine heure de décision. La différence tient à l'intention déclarée.
- **Résultat du test** : il est immédiat, à l'arrivée au centre, et non différé.
- **Hypothèses non calibrées** : les effets des masques et de la distance sont des hypothèses de jeu, sans lien avec un pathogène réel.
- **Pas encore de campagne** : aucune campagne pré-enregistrée ne compare encore règles et panel sur ce scénario.
