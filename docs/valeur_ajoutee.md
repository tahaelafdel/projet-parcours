# Valeur ajoutée des modèles : ce qui change selon les décideurs et le mode

Toutes les valeurs viennent des campagnes de [résultats de conformité](resultats_conformite.md) : ville de Corvale, 60 habitants, 14 jours simulés, mêmes graines pour chaque bras, critères fixés avant la collecte. Les figures sont régénérées par `python -B -m experiments.figures_valeur`.

## En bref

| Question | Réponse mesurée |
|---|---|
| Les modèles changent-ils ce que croient les habitants ? | **Oui.** Les habitants confiés à un modèle adoptent plus souvent la vraie cause : exactitude 0,50 sous règles, 0,61 avec Phi-4 mini, 0,60 avec Gemma 3 1B + OpenJEV. |
| Font-ils émerger un récit commun ? | **Non, au contraire.** Le consensus baisse de 0,02 à 0,12 : certains messages rédigés sont déformés ou vagues, et la rumeur du puits progresse en bas quartier. |
| Faut-il confier tous les habitants au grand modèle ? | **Non pour le coût, oui pour l'épidémie.** L'hybride fait 70 % d'appels en moins et consomme environ 5 fois moins d'énergie, avec le même consensus. Mais il ne reproduit pas la baisse d'infections du « tout grand » dans 2 à 3 graines sur 5. |
| Le mode de temps compte-t-il ? | **Oui.** En asynchrone, les décisions arrivent 5,6 à 7 h simulées en retard ; les infections augmentent dans 3 graines sur 5 (0 à +10), jamais elles ne baissent. |

## 1. Coût selon le nombre et la taille des modèles

![Coût par run](figures/cout_modeles.svg)

| Bras | Habitants confiés | Appels par run | Tokens par run | Durée par run | Énergie GPU nette |
|---|---|---|---|---|---|
| Règles | 0 | 0 | 0 | 17 à 19 s (campagne O/J) | ≈ 0 |
| Hybride | 6 Gemma 3 4B + 12 Gemma 3 1B | 504 | 114 994 | 138 s | 1,5 Wh |
| 18 confiés au 4B | 18 Gemma 3 4B | 504 | — | — | 2,8 Wh |
| Tout grand | 60 Gemma 3 4B | 1 680 | 380 098 | 572 s | 8,2 Wh |

Énergie : moyenne de la campagne E5-bis (graines 3041, 9157, 21839, 34213, 47093). Appels, tokens et durée : campagne E5.

## 2. Effet sur l'épidémie selon les décideurs

![Infections par graine](figures/infections_decideurs.svg)

| Graine | Règles | Hybride | Tout grand |
|---|---|---|---|
| 4207 | 39 | 31 | 51 |
| 7301 | 59 | 47 | 47 |
| 16033 | 36 | 40 | 45 |
| 26171 | 50 | 53 | 53 |
| 58757 | 58 | 53 | 53 |

Le consensus J1–J7 est identique dans les trois bras (0,407) : dans cette campagne, les modèles choisissent seulement l'action, pas la croyance. Gemma 3 4B choisit une précaution à chaque décision (précautions finales 1,00 contre 0,57 pour l'hybride). Sur les graines E5-bis, confier les 18 habitants au seul Gemma 3 4B redonne exactement les infections du « tout grand » : ce sont les 12 habitants confiés au petit modèle qui expliquent l'écart de l'hybride.

## 3. Effet sur les croyances

![Exactitude des croyances](figures/exactitude_croyances.svg)

| Bras | Exactitude finale | Consensus J1–J7 (écart aux règles) | Messages rédigés par run |
|---|---|---|---|
| Règles | 0,50 | — | phrases types |
| Phi-4 mini autonome (18 habitants) | 0,61 | −0,02 à −0,06 | 200 à 243, dont 86 % fidèles |
| Gemma 3 1B rédige, OpenJEV choisit l'action | 0,57 à 0,63 | −0,07 à −0,12 | 10 à 27 |

Ville divisée (`corvale_divisee`). Exemple de basculement retracé message par message : `python -B -m experiments.echanges --seed 26171` (section B4 des résultats).

## 4. Synchrone ou asynchrone

![Synchrone contre asynchrone](figures/temps_sync_async.svg)

| Mesure | Synchrone | Asynchrone |
|---|---|---|
| Retard moyen des décisions | 0 | 5,6 à 7,0 h simulées |
| Décisions de modèle par run | 504 | 389 à 424 |
| Infections (graines 4207 à 58757) | 39, 58, 26, 46, 54 | 39, 58, 36, 54, 60 |
| Durée murale moyenne | 122 s | 109 s |

La reprise sur cinq autres graines (C5-bis) donne le même sens : l'asynchrone n'a jamais diminué les infections, mais l'effet varie de 0 à +14 et ne suit pas la taille du retard.

## Limites

Cinq graines par bras, une seule ville fictive, un seul modèle par taille. Les écarts d'infections dépendent fortement de la graine. Le détecteur de sortie de rôle ne repère que les formulations explicites. Ces résultats décrivent Corvale, pas une épidémie réelle.
