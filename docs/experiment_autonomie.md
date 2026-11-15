# Campagne : effet de l’autonomie des habitants

Plan fixé le 15 novembre 2026, avant toute collecte.

## Question

Quand des habitants confiés à un modèle peuvent expliquer et mémoriser leurs décisions, changer de croyance vers une cause reçue, prévenir un proche et choisir un lieu, la diffusion des récits, le consensus et l’épidémie changent-ils, par rapport au même modèle limité au choix de l’action et à la baseline à règles ?

## Bras

| Bras | Décideur | Autonomie |
|---|---|---|
| A | Règles pour les 60 habitants | — |
| P | Phi-4 mini (GPU) pour 18 habitants (30 %), règles pour les autres | action seule |
| Q | Phi-4 mini (GPU) pour les mêmes 18 habitants | raison, croyance, alerte et lieu |

Phi-4 mini est retenu parce que c’est le modèle génératif qui variait le plus ses choix lors de la comparaison sur GPU. Les 18 habitants sont choisis par `openjev_agents`, répartis entre les profils, identiques dans P et Q pour une même graine. Mêmes graines que les autres campagnes (4207, 7301, 16033, 26171, 58757), 60 habitants, 14 jours, mode synchrone, recherche mémoire sans embeddings neuronaux (identique dans les trois bras).

## Mesures par run

Consensus moyen J1–J7, consensus final, exactitude finale de la cause, infections cumulées, contacts par jour, émergence d’un récit commun, part des précautions finales ; pour P et Q : décisions du modèle tentées et appliquées, durée murale ; pour Q : changements de croyance appliqués et refusés, alertes transmises et refusées, lieux choisis et refusés.

## Critères, fixés avant les résultats

Différences appariées par graine Q − P (effet propre de l’autonomie) et Q − A. Un effet est dit **observé** si la différence de consensus moyen J1–J7 atteint 0,05 dans la même direction pour au moins quatre graines sur cinq ; même règle pour les infections cumulées avec un seuil de 3 habitants. Aucun test de significativité. Toutes les valeurs, la médiane et l’étendue des différences sont publiées, y compris si aucun effet n’est observé.

Attente déclarée : davantage de messages relayés dans Q (alertes), donc un consensus J1–J7 plus élevé que dans P ; sens de l’effet sur les infections non prédit.

## Exclusions

Un run est exclu seulement s’il ne termine pas les 336 pas ou si le serveur du modèle tombe en cours de route ; il est alors relancé une fois avec la même graine, et les deux tentatives sont rapportées. Un run où moins de 80 % des décisions du modèle sont appliquées est conservé mais signalé.
