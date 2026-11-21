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


## Avenant du 21 novembre 2026 · nouvelles campagnes sur E5 et C5 (avant collecte)

Fixé avant toute collecte. Les critères d’origine de E5 et de C5 ne sont **pas** modifiés : les résultats du 17 novembre (E5 partiel, C5 non rempli) restent publiés tels quels. Ces campagnes les mettent à l’épreuve sur de nouvelles graines et testent une explication, sans repêcher l’ancien résultat. Si un critère est rempli ici, la conclusion s’énonce « confirmé sur de nouvelles graines » ou « seulement avec ce nouveau réglage », jamais « corrigé ».

**Graines** : 3041, 9157, 21839, 34213 et 47093, jamais utilisées dans une campagne ni dans un réglage. Scénario `corvale_divisee`, 60 habitants, 14 jours, action seule. Un run qui ne termine pas est relancé une fois ; les deux tentatives sont rapportées. Aucun test de significativité ; toutes les valeurs par graine, médiane et étendue sont publiées.

### E5-bis · le mélange de tailles compte-t-il, ou seulement le nombre d’habitants confiés ?

Observation de départ : sur les cinq graines d’origine, G (60 habitants Gemma 3 4B) choisit une précaution pour tous à chaque décision (précautions finales 1,00) et réduit les infections sur une graine seulement (−20) ; H en diffère de plus de 3 dans 2 graines sur 5.

Hypothèse H-E5a : l’écart d’infections entre H et G vient de ce que G confie des décisions aux 60 habitants, pas de la taille du modèle. Trois bras :
- **H** : allocation hybride du scénario (6 habitants Gemma 3 4B, 12 Gemma 3 1B, 42 aux règles), inchangée ;
- **H2** : les mêmes 18 habitants confiés, tous à Gemma 3 4B, les 42 autres aux règles ;
- **G** : 60 habitants Gemma 3 4B.

Critères, appliqués à H − G et à H2 − G, avec les seuils de E5 : « à apport comparable » = écart absolu de consensus J1–J7 d’au plus 0,05 et d’infections d’au plus 3 dans au moins quatre graines sur cinq. Prédiction déclarée : H et H2 se ressemblent (écart d’infections d’au plus 3 dans au moins quatre graines), ce qui attribuerait l’écart à G au nombre d’habitants confiés. Si H − G se reproduit hors seuil dans au moins quatre graines, la conclusion de E5 devient « gain de sobriété net, apport non comparable sur l’épidémie » sur dix graines au total, sans nuance.

Mesures par run : appels, tokens, durée, **énergie du GPU** (puissance échantillonnée chaque seconde, énergie nette comme dans `experiments/energie.py`), consensus, infections, précautions finales.

### C5-bis · le retard asynchrone dépend-il de la vitesse du monde ?

Observation de départ : en asynchrone, le monde avance d’un pas toutes les 0,25 s pendant que le modèle répond ; retard moyen de 5,6 à 7,0 heures simulées, infections Pa − P de 0, 0, +10, +8 et +6.

Hypothèse H-C5a : l’effet sur les infections croît avec le retard. Trois bras, Phi-4 mini, action seule, 18 habitants :
- **P** : synchrone ;
- **Pa** : asynchrone, un pas toutes les 0,25 s (réglage d’origine) ;
- **Pb** : asynchrone, un pas toutes les 0,5 s (le modèle dispose de deux fois plus de temps par pas simulé).

Prédictions déclarées : (1) le retard moyen de Pb est inférieur à celui de Pa d’au moins une heure simulée dans au moins quatre graines ; (2) Pb − P est plus petit que Pa − P (en infections) dans au moins quatre graines ; (3) reproduction du critère d’origine : Pa − P d’au moins +3 infections dans au moins quatre graines. Chaque prédiction est jugée séparément. Mesures : celles de C5, plus la durée murale.

### J4 · un rédacteur plus grand corrige-t-il les messages ? (facultative, si le temps le permet)

Observation de départ : les messages de Gemma 3 1B sont souvent génériques et affirment une cause que l’auteur ne croit pas (campagne O/J). Bras **J4** : OpenJEV choisit l’action, Gemma 3 4B rédige (18 habitants), autonomie complète. Comparaisons : J4 − O et J4 − J, avec les seuils de l’avenant du 18 novembre (0,05 de consensus ou 3 infections, même sens dans au moins quatre graines) ; mesure de la part de messages fidèles (la cause lue est celle que croit l’auteur). Prédiction déclarée : la part de messages fidèles de J4 dépasse celle de J (47 % au total sur les cinq graines d’origine : 0, 15, 0, 13 et 16 messages fidèles sur 14, 19, 10, 23 et 27 rédigés) dans au moins quatre graines. Cette campagne n’a pas de prédiction sur le consensus ni sur les infections.

### Coût estimé et ordre

H, H2 et G : environ 140 s, 170 s et 570 s par run, soit environ 1 h 15 pour cinq graines. P, Pa et Pb : environ 2 minutes par run, soit environ 35 minutes. J4 : environ 25 minutes par run, soit environ 2 h. Ordre : E5-bis, C5-bis, puis J4. Le GPU n’est utilisé que par une campagne à la fois et aucun autre travail GPU ne tourne pendant la mesure d’énergie.

### Ce qui n’est pas retesté ici

- **A2, effet sur le consensus.** L’attente (écart de 0,05 sur quatre graines) n’a pas été confirmée ; elle reste rapportée comme non confirmée, sans nouvelle campagne.
- **A1, ablation du retrieval.** Le résultat est nul par construction de la mesure (le scénario ne fait pas évoluer les récits différemment selon le retrieval). Un scénario conçu pour que le rappel d’un échange ancien compte exigerait un nouveau scénario, hors de ce plan. Le rappel lui-même est démontré par test.
- **Énergie des runs de 14 jours des campagnes de conformité.** Mesurée seulement dans E5-bis.
