# Plan de mise en conformité avec le sujet « Mondes Vivants »

Fixé le 16 novembre 2026, après relecture du sujet (`Mondes-Vivants_Projet-5A-IABD.html`) : 23 exigences, dont 14 de socle. Ce plan liste les écarts constatés, la correction prévue et la preuve attendue. Les critères des campagnes sont fixés ici, avant toute collecte.

## Écarts et corrections

| Exigence | Écart constaté | Correction | Preuve attendue |
|---|---|---|---|
| A2 (socle) | Les messages entre habitants sont des affirmations codées, pas du langage naturel. | Les habitants confiés à un modèle écrivent leur message en une phrase. Le moteur l’interprète par mots-clés pour en tirer la cause transmise : un message vague ne transmet rien. Un destinataire à règles applique ses seuils de confiance. Un destinataire confié à un modèle lit le texte dans son contexte et décide lui-même s’il change de croyance. Les agents à règles relaient par phrases types. | Tests ; campagne A2 ; textes visibles dans l’inspecteur. |
| O1 / A4 | Aucun taux de sortie de rôle mesuré. | Détecteur de sortie de rôle sur les raisons et les messages (posture d’assistant, mention d’IA ou de fiction). Un message hors rôle n’est pas transmis. Incidents comptés par run. | Taux publié par run dans la campagne A2. |
| B3 (socle) | Dans tous les runs réels, l’émergence vaut 0. | Modèle de communication optionnel : un bulletin n’atteint directement qu’une partie de la ville, puis se transmet de proche en proche avec une probabilité par heure de décision. Deux scénarios contrastés : confiance partagée et ville divisée. | Campagne B3 sur cinq graines par scénario. |
| E2 (socle) | Les croyances ne varient pas d’une graine à l’autre. | Le même modèle de communication rend la diffusion aléatoire : la dispersion du consensus devient mesurable. Le scénario d’origine reste inchangé (archive M10 reproduite). | Dispersion du consensus non nulle dans les nouvelles campagnes. |
| C1 (socle) | Le jeu n’utilise pas Kafka. | Pont Kafka dans la passerelle : chaque événement de la partie est publié, un consommateur le projette, et les indicateurs affichés dans Godot viennent de cette projection, avec le décalage mesuré. Schéma d’événements v2 (texte des messages, indicateurs d’émergence). | Vérification de bout en bout du jeu avec Kafka. |
| C5 | Comparaison sync/async à deux agents seulement. | Mode asynchrone où une décision tardive s’applique à son arrivée, avec son retard mesuré. Campagne à 18 habitants. | Campagne C5. |
| E5 | Pas de comparaison avec « grand modèle partout » à échelle égale. | Campagne sur GPU : hybride contre tout grand. | Campagne E5. |
| Livrables | Rapport court, installation non documentée pour les modèles. | Rapport hybride réécrit (technique, mini-article, sobriété), script de vérification de l’installation, version v1.2.0. | Documents et tag. |

## Campagnes préenregistrées

Graines 4207, 7301, 16033, 26171 et 58757, 60 habitants, 14 jours. Aucun test de significativité. Toutes les valeurs par graine, la médiane et l’étendue sont publiées. Un run qui ne termine pas est relancé une fois avec la même graine et les deux tentatives sont rapportées.

Scénarios : `corvale_divisee` (confiances du sujet : 0,70 en haut, 0,40 en bas) et `corvale_confiance` (0,70 dans les deux quartiers). Dans les deux, un bulletin atteint directement chaque habitant avec une probabilité de 0,5 et une cause adoptée se transmet à chaque proche avec une probabilité de 0,25 par heure de décision. Ces valeurs sont réglées sur la graine 1, qui n’entre dans aucune campagne.

**B3 — l’indicateur distingue-t-il l’émergence de son absence ?** Règles seules. Critère : E = 1 dans au moins quatre runs sur cinq de `corvale_confiance` et E = 0 dans au moins quatre runs sur cinq de `corvale_divisee`.

**A2 — les messages en langage naturel changent-ils les croyances ?** Scénario `corvale_divisee`. Bras A (règles), P (Phi-4 mini, action seule, 18 habitants) et L (Phi-4 mini autonome avec messages rédigés). Mesures : messages rédigés, part des messages dont la cause interprétée correspond à la croyance de l’auteur (fidélité), messages sans cause identifiable, changements de croyance qui suivent la réception d’un message rédigé, taux de sortie de rôle, consensus J1–J7, exactitude finale, infections. Critère : au moins un changement de croyance consécutif à un message rédigé dans au moins quatre runs L sur cinq. Attente déclarée : fidélité inférieure à 100 %, consensus de L différent de P d’au moins 0,05 dans au moins quatre graines.

**C5 — synchrone contre asynchrone.** Scénario `corvale_divisee`, Phi-4 mini, action seule, 18 habitants. En asynchrone, le monde avance d’un pas toutes les 0,25 s pendant que le modèle répond ; une décision s’applique à son arrivée. Hypothèse déclarée : l’asynchrone retarde les précautions (retard moyen d’au moins deux heures simulées), d’où au moins 3 infections de plus que le synchrone dans au moins quatre graines sur cinq, pour une durée murale plus courte. Mesures : retard des décisions, décisions tardives appliquées et refusées, infections, contacts, consensus, durée.

**E5 — sobriété.** Scénario `corvale_divisee`, action seule. Bras H (6 habitants Gemma 3 4B, 12 Gemma 3 1B, 42 aux règles, selon l’allocation par profil du scénario) et G (60 habitants Gemma 3 4B). Critère du sujet : le gain de H en appels, tokens et durée est démontré « à apport comparable », c’est-à-dire un écart absolu de consensus J1–J7 d’au plus 0,05 et d’infections d’au plus 3 dans au moins quatre graines sur cinq.

## Ce qui ne sera pas corrigé ici

L’installation sur une seconde machine et la démonstration manuelle restent à faire par les auteurs. Le fine-tuning est hors sujet. La beauté de la scène 3D n’est pas un critère : le sujet demande une scène lisible.


## Avenant du 18 novembre 2026 · OpenJEV pour l’action, modèle local pour le reste

Fixé avant collecte. Scénario `corvale_divisee`, graines habituelles, 18 habitants confiés (mêmes habitants que P et L). Bras **O** : OpenJEV 2B choisit l’action seul, sans rédaction. Bras **J** : Gemma 3 1B rédige raison, croyance, message et lieu, puis OpenJEV choisit l’action en lisant ce raisonnement. Comparaisons : J − O (apport de la rédaction), J − A et O − A (apport par rapport aux règles), et J face à L (Phi-4 mini autonome) à titre descriptif, les modèles différant.

Mesures : celles de A2 et C5, plus la part des actions OpenJEV qui diffèrent de l’action proposée par le rédacteur. Critères : un effet est observé si la différence de consensus J1–J7 atteint 0,05, ou celle des infections 3, dans la même direction pour au moins quatre graines sur cinq. Attente déclarée : J diffère de O par l’exactitude finale (le rédacteur peut adopter la cause reçue), pas par le consensus ni les infections, puisque l’action reste choisie par OpenJEV dans les deux bras.
