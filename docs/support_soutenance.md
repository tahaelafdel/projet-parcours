# FIÈVRE GRISE · Trame de présentation

Cette trame accompagne le [rapport technique](rapport_technique.md) et les archives de résultats. Le support de diapositives correspondant (14 diapositives, notes de l’orateur incluses) est publié comme artefact privé de l’auteur, exportable en PowerPoint ou PDF : https://claude.ai/artifact/8pQqjfAHKY6qxgbPsY8oy3

## 1. Question et monde étudié

- Corvale est une ville fictive de deux quartiers.
- La simulation suit simultanément une épidémie SEIR spatiale et la circulation de récits.
- Question étudiée : un contexte commun apparaît-il et comment les décisions influencent-elles les contacts ?

## 2. Fonctionnement

- Python simule les habitants et leurs contacts. Godot présente le monde comme un jeu pixel art sans joueur : menu, paramètres, partie observée, pause et bilan. [Charte pixel](charte_pixel.md).
- Une mémoire filtrée par agent et par temps alimente les décisions locales.
- Gemma 1B et 4B proposent des actions. Le moteur les valide et applique les règles en repli.
- Kafka et SQLite conservent le flux de la baseline instrumentée. Le rejeu scellé permet la lecture de secours.

## 3. Protocole

- Cinq graines appariées, 60 habitants et 14 jours simulés.
- Baseline à règles comparée à une allocation de 42 agents à règles, 12 agents Gemma 1B et 6 agents Gemma 4B.
- Le consensus porte sur le récit complet. L'émergence exige aussi une durée, une présence dans les deux quartiers et des relais tracés.

## 4. Résultats règles–hybride

- Les cinq runs hybrides ont chacun appliqué 504 décisions.
- Le consensus moyen J1–J7 est de 31,67 % dans les deux conditions. H3 n'est pas soutenue.
- Les infections cumulées passent en moyenne de 47,8 à 40,2. Les différences par graine sont −8, −12, −12, +4 et −10.
- L'effet du modèle, de la mémoire et des autres choix de politique n'est pas isolé.

## 5. Coûts et limites

- Durée moyenne observée des runs complets : 9,12 s pour les règles et 850,13 s pour l'hybride.
- CodeCarbon couvre la machine entière et estime certaines composantes. Les runs longs M12 n'ont pas de mesure d'énergie.
- Les modèles peuvent produire une réponse valide qui ne correspond pas à l'annotation du scénario.

## 6. Démonstration et robustesse

- Lancer une nouvelle simulation depuis le menu du jeu, puis montrer un habitant, sa mémoire, une rumeur, les courbes et le cycle jour et nuit.
- Montrer les modes temporels en redémarrant la passerelle avec la configuration appropriée.
- En secours, lire l'archive scellée avec les services d'inférence et Kafka arrêtés.
- L'essai automatisé couvre aussi la coupure Kafka, les doublons et le repli sans modèle. [Déroulé](demo_soutenance.md) · [Incidents](historique/soutenance_incident.md).

## 7. Ablations et OpenJEV

- Retrieval retiré sur cinq graines : 0 retournement de récit et couverture identique (0,506) dans les deux bras. Aucun effet mesuré sur ces indicateurs.
- Sync contre async sur cinq paires à deux agents LLM : délai restreint identique entre modes. H5 n'est pas tranchée à cette échelle.
- OpenJEV 2B servi en local sur GPU : 3 actions valides et 2 accords sur 3 cas annotés, comme les règles et Gemma.
- Les ablations OpenJEV et tout grand sont planifiées et pilotées sur 24 heures, mais non exécutées faute de temps de calcul.

## 8. Travaux encore ouverts

- Comparaison sync/async avec davantage d'agents LLM sur des runs complets.
- Campagnes OpenJEV et tout grand sur cinq graines.
- Installation complète sur une seconde machine et démonstration manuelle sur le poste prévu.

Ces résultats décrivent un monde fictif et ses règles. Ils ne constituent pas une prévision sanitaire.
