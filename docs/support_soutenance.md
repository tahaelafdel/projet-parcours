# FIÈVRE GRISE · Trame de présentation

Cette trame accompagne le [rapport technique](rapport_technique.md) et les archives de résultats. Les essais asynchrones complets et les ablations restent à terminer.

## 1. Question et monde étudié

- Corvale est une ville fictive de deux quartiers.
- La simulation suit simultanément une épidémie SEIR spatiale et la circulation de récits.
- Question étudiée : un contexte commun apparaît-il et comment les décisions influencent-elles les contacts ?

## 2. Fonctionnement

- Python simule les habitants et leurs contacts. Godot affiche le monde.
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

- Montrer un habitant, sa mémoire, une rumeur et les courbes.
- Montrer les modes temporels en redémarrant la passerelle avec la configuration appropriée.
- En secours, lire l'archive scellée avec les services d'inférence et Kafka arrêtés.
- L'essai automatisé couvre aussi la coupure Kafka, les doublons et le repli sans modèle. [Déroulé](demo_soutenance.md) · [Incidents](soutenance_incident.md).

## 7. Travaux encore ouverts

- Comparaison sync/async sur des runs complets avec une lignée comparable des actions LLM.
- Ablations de la mémoire et d'OpenJEV, ainsi que comparaison à taille et horizon égaux avec le grand modèle partout.
- Installation complète sur un environnement vierge et répétition interactive de la soutenance.

Ces résultats décrivent un monde fictif et ses règles. Ils ne constituent pas une prévision sanitaire.
