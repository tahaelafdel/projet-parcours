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

## Résultats (15 runs sur 15, collectés le 15 novembre 2026)

Tous les runs ont atteint 336 pas. Dans P et Q, les 504 décisions du modèle ont été appliquées dans chaque run. Données : `results/autonomie/summary.csv` et `paired.csv`.

| Mesure (moyenne des 5 graines) | A règles | P action seule | Q autonome |
|---|---|---|---|
| Consensus moyen J1–J7 | 0,317 | 0,317 | 0,355 |
| Exactitude finale de la cause | 0,50 | 0,50 | 0,67 |
| Infections cumulées | 47,8 | 45,8 | 46,4 |
| Contacts par jour | 1 293 | 1 088 | 1 096 |
| Précautions finales | 0,36 | 0,56 | 0,56 |
| Émergence d’un récit commun | 0 sur 5 | 0 sur 5 | 0 sur 5 |
| Durée murale par run | 7 s | 105 s | 393 s |

Dans Q, chaque run compte 10 changements de croyance appliqués et 3 refusés (cause jamais reçue), 51 à 53 alertes transmises et 27 à 30 refusées (rien à transmettre), et 0 à 8 lieux choisis.

### Selon les critères fixés avant les résultats

- **Consensus, Q − P :** +0,038 pour chacune des cinq graines. La direction est constante, mais l’écart reste sous le seuil de 0,05 : **aucun effet observé** au sens du plan. Q − A donne le même +0,038.
- **Infections, Q − P :** +4, −1, 0, 0, 0 (médiane 0) : **aucun effet observé**. Q − A : 0, −4, −5, +5, −3.
- **Attente déclarée** (consensus plus élevé dans Q) : direction confirmée, ampleur sous le seuil.

### Lecture

- **Les croyances ne varient pas avec la graine.** Changements de croyance, consensus et exactitude sont identiques d’une graine à l’autre : la diffusion des messages ne dépend pas du hasard dans ce scénario, seule l’épidémie en dépend. Les cinq graines répètent donc la même dynamique de croyances, ce qui explique l’écart rigoureusement constant de +0,038. Elles ne constituent pas cinq observations indépendantes pour cette mesure, comme déjà constaté dans M12 (consensus de 31,67 % dans tous les runs).
- **L’autonomie améliore surtout l’exactitude.** Dix habitants confiés au modèle adoptent la cause du bulletin qu’ils avaient reçue mais que les règles ne leur faisaient pas adopter, d’où une exactitude finale de 0,67 au lieu de 0,50.
- **Les alertes se propagent peu.** Une cinquantaine d’alertes par run n’ont pas fait émerger de récit commun : les destinataires appliquent les mêmes seuils de confiance que pour les autres messages, et la plupart avaient déjà reçu le bulletin.
- **L’effet sur l’épidémie vient du modèle, pas de l’autonomie.** Avec Phi-4 mini, avec ou sans autonomie, les habitants confiés au modèle prennent plus de précautions (0,56 contre 0,36) et les contacts baissent d’environ 16 %. Par rapport aux règles, les infections de P varient de −4, −3, −5, +5 et −3 : la règle du plan (au moins 3 habitants dans la même direction pour quatre graines sur cinq) serait remplie. Ce contraste P − A ne faisait pas partie des deux comparaisons préenregistrées : ce résultat est exploratoire.
- **Coût :** l’autonomie multiplie la durée d’un run par environ 3,7 par rapport au même modèle limité à l’action.

Ces résultats décrivent un monde fictif, un seul modèle et une seule allocation de 18 habitants. Ils ne disent rien de comportements humains réels.
