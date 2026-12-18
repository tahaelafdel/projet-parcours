# M13 · Réglages des décisions et événements

## Budget de sortie structuré

La campagne M12 a produit 2 520 réponses structurées avec un maximum observé de 13 tokens de sortie. Le plafond de sortie de `StructuredBenchmark` passe de 128 à 32 tokens. Le pilote de dialogue libre M06 conserve son budget distinct.

Deux pilotes synchrones de 24 heures avec la graine 4207 utilisent les mêmes 18 agents et les deux modèles locaux. Le premier avait un plafond de 128 tokens, le second de 32. Les 36 propositions sont acceptées dans chacun et les 36 actions correspondent. Le maximum observé est de 13 tokens dans les deux essais. Le second pilote a passé le rejeu des 25 états. Les durées respectives de 45,45 s et 52,02 s ne montrent pas de gain de temps sur ces deux passages.

Un plafond inférieur peut provoquer une réponse tronquée sur d'autres contextes. Le validateur rejette une sortie inexploitable et applique le repli. Les résultats de la campagne M12 restent associés à l'ancien plafond.

## Cadence et mémoire

La session interactive conserve les rendez-vous à 8 h et 16 h et le déclenchement après nouvel épisode. Le pilote limite la session à trois tentatives et deux par personnage. La campagne M12 complète utilise une cadence distincte de 504 opportunités par run. Le comparatif M11 sur une graine a atteint trois appels tant en déclenchement par épisode qu'à horaire fixe. Il ne justifie pas une réduction supplémentaire de fréquence.

Le contexte utilise au plus trois résultats mémoire et un plafond d'entrée de 1 024 tokens. Les prompts de la campagne M12 avaient un maximum observé de 196 tokens d'entrée. L'évaluation de recherche sur huit requêtes a obtenu cinq sources pertinentes sur huit retournées. Réduire davantage le nombre de souvenirs exige une ablation mesurant la qualité et la couverture.

## Granularité

Le pipeline événementiel conserve un événement par paire en contact et par pas. Les KPI agrègent à chaque pas. Ce choix permet d'auditer les expositions. Les essais à 120 habitants ont produit 65 726 événements et une médiane de 30,14 s entre enregistrement d'un événement et projection de l'indicateur de fin de pas. Une agrégation plus forte réduirait potentiellement la charge mais ferait perdre des détails utiles à l'audit. La granularité est conservée pour cette version.

La suite complète de 33 tests et le rejeu à 337 états ont été vérifiés après le changement. Une campagne longue avec le nouveau plafond reste à réaliser pour quantifier ses effets au-delà du pilote.
