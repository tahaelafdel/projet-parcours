# Résultats des campagnes de conformité

Campagnes du [plan du 16 novembre 2026](historique/plan_conformite.md), dont les critères ont été fixés et committés avant toute collecte. Graines 4207, 7301, 16033, 26171 et 58757, 60 habitants, 14 jours. Tous les runs ont atteint 336 pas, et toutes les décisions des modèles ont été appliquées. Données : `results/conformite/summary.csv`, `paired.csv` ; textes des messages : `results/conformite/messages/`. Lanceur : `python -B -m experiments.conformite`.

## B3 · L’indicateur distingue l’émergence de son absence

| Scénario | E par graine | Jour de confirmation | Consensus moyen J1–J7 | Exactitude finale |
|---|---|---|---|---|
| `corvale_confiance` (confiance 0,70 partout) | 1, 1, 1, 1, 1 | J6 dans les cinq runs | 0,621 à 0,679 | 0,98 |
| `corvale_divisee` (0,70 en haut, 0,40 en bas) | 0, 0, 0, 0, 0 | — | 0,379 à 0,438 | 0,50 |

**Critère rempli** (E = 1 dans au moins quatre runs sur cinq d’un scénario et E = 0 dans au moins quatre runs sur cinq de l’autre). Dans la ville divisée, le quartier bas ne dépasse jamais le seuil de 60 % : le récit du dispensaire reste majoritaire en haut et minoritaire en bas. L’indicateur ne réagit donc pas à la seule ressemblance des réponses : avec des agents à règles identiques, il sépare les deux villes selon la condition de diffusion dans les deux quartiers. Les deux scénarios utilisent le modèle de communication aléatoire (portée 0,5, relais 0,25), réglé sur la graine 1, hors campagne.

## E2 · Dispersion entre graines

Avec la diffusion aléatoire, le consensus varie d’une graine à l’autre dans la ville divisée : 0,407 en moyenne, écart-type 0,022 sous règles (il valait 0 avec la diffusion déterministe d’origine). Les cinq graines sont désormais cinq observations distinctes pour les mesures de croyance.

## A2 · Messages en langage naturel (bras L contre P et A)

| Par run (5 runs L) | Valeurs |
|---|---|
| Messages rédigés par Phi-4 mini | 200, 219, 225, 239, 243 |
| Fidèles (la cause lue est celle que croit l’auteur) | 176, 176, 196, 216, 210 (86 % en moyenne) |
| Déformés (une autre cause) | 17, 24, 13, 11, 12 |
| Vagues (aucune cause lisible) | 7, 19, 16, 12, 21 |
| Changements de croyance qui suivent un message rédigé | 4, 5, 2, 6, 3 |
| Changements de croyance décidés par le modèle | 21, 24, 25, 27, 23 |
| Sorties de rôle détectées / textes contrôlés | 0 / 704, 0 / 723, 0 / 729, 0 / 743, 0 / 747 |

**Critère principal rempli** : au moins un changement de croyance consécutif à un message rédigé dans les cinq runs. **Attente déclarée** : fidélité inférieure à 100 %, confirmée (86 %) ; consensus de L différent de P d’au moins 0,05 dans quatre graines, **non observée** : L − P vaut −0,060, −0,024, −0,029, −0,062 et −0,036 (deux graines seulement atteignent le seuil, et le sens est une baisse). L’exactitude finale monte de 0,50 à 0,61 en moyenne (+0,07 à +0,13 selon la graine). Les infections de L − P valent 0, +2, +14, +8 et +3.

Lecture : les habitants confiés au modèle adoptent plus souvent la cause exacte, mais leurs messages, parfois déformés ou vagues, et les adoptions de la rumeur du puits fragmentent le récit commun au lieu de le renforcer. Le détecteur de sortie de rôle n’a rien relevé ; il ne repère que des formulations explicites, et une lecture humaine d’un échantillon reste nécessaire pour juger la posture des messages.

## C5 · Synchrone contre asynchrone (bras Pa contre P)

Hypothèse déclarée : l’asynchrone retarde les précautions d’au moins deux heures simulées, d’où au moins 3 infections de plus que le synchrone dans quatre graines sur cinq, pour une durée murale plus courte.

| Mesure | P synchrone | Pa asynchrone |
|---|---|---|
| Retard moyen des décisions | 0 | 5,6 à 7,0 heures simulées |
| Décisions du modèle par run | 504 | 389 à 424 (−20 % : un habitant qui attend sa réponse ne redemande pas) |
| Infections | 39, 58, 26, 46, 54 | 39, 58, 36, 54, 60 |
| Contacts par jour (moyenne) | 1 082 | 1 153 |
| Durée murale moyenne | 122 s | 109 s |

Retard : **confirmé**. Infections Pa − P : 0, 0, +10, +8, +6, **critère non rempli** (trois graines sur cinq). Durée : plus courte de 11 %. Le consensus est identique dans les deux modes (bras à action seule : les décisions ne changent pas les croyances). Réponse à la question Q6 du jury : le résultat sur les croyances tient dans les deux modes ; l’effet sur l’épidémie dépend du mode dans trois graines sur cinq, par le retard des précautions et la baisse du nombre de décisions.

## E5 · Sobriété (bras H contre G)

H : 6 habitants Gemma 3 4B, 12 Gemma 3 1B et 42 aux règles, selon l’allocation par profil du scénario. G : les 60 habitants Gemma 3 4B. Action seule, modèles sur GPU.

| Mesure (moyenne des 5 graines) | H hybride | G tout grand | Gain de H |
|---|---|---|---|
| Appels de modèle par run | 504 | 1 680 | −70 % |
| Tokens par run | 114 994 | 380 098 | −70 % |
| Durée murale par run | 138 s | 572 s | −76 % |
| Consensus J1–J7 | 0,407 | 0,407 | écart 0 dans les 5 graines |
| Infections | 31, 47, 40, 53, 53 | 51, 47, 45, 53, 53 | −20, 0, −5, 0, 0 |
| Contacts par jour | 1 150 | 1 083 | |
| Précautions finales | 0,57 | 1,00 | |

Critère du sujet, « à apport comparable » : écart de consensus d’au plus 0,05 dans au moins quatre graines, **rempli** (cinq sur cinq) ; écart d’infections d’au plus 3 dans au moins quatre graines, **non rempli** (trois sur cinq). Le gain de sobriété est net, mais l’apport n’est pas comparable sur l’épidémie : Gemma 3 4B choisit une précaution pour tous les habitants à chaque décision (précautions finales 1,00), et la différence d’infections dépend de la graine (−20 sur la graine 4207, 0 sur trois graines). Sous règles, la même ville compte 39, 59, 36, 50 et 58 infections. La conclusion honnête est donc : l’hybride économise 70 % des appels sans changer le récit commun, mais ne reproduit pas, dans deux graines sur cinq, la baisse d’infections obtenue en confiant tous les habitants au grand modèle.


## B4 · Les échanges qui précèdent un basculement

`python -B -m experiments.echanges --seed 26171` rejoue un run du bras L (ville divisée, Phi-4 mini autonome), repère la journée où le consensus varie le plus, puis remonte de chaque changement de croyance de cette journée au message reçu qui le précède. Résultat : `results/conformite/echanges.json`.

Le plus fort basculement a lieu au **jour 4** : le consensus passe de 0,217 à 0,417 (+0,20). 18 changements de croyance ont lieu ce jour-là :

- **4 à 80 h, avant le bulletin**, par messages entre habitants. Un parent du quartier haut relaie à un voisin et à un parent du quartier bas que la fièvre passe par les contacts rapprochés ; une personne vulnérable du quartier bas relaie la rumeur du puits à un voisin, qui l’adopte (sa confiance est basse). Le sceptique, confié au modèle, écrit à un voisin : « Je te conseille de réduire tes contacts pour éviter la maladie_inventee. » Le moteur lit « contacts » et transmet la cause contact rapproché ; le voisin, lui aussi confié au modèle, l’adopte. Le message trahit l’opinion de son auteur et laisse passer une étiquette interne (`maladie_inventee`) : c’est une sortie de rôle que le détecteur ne voit pas, faute de formulation explicite.
- **4 à 81 h**, à la réception directe du bulletin du dispensaire dans le quartier haut.
- **10 à 88 h**, à l’heure de décision suivante : 3 relais du récit du dispensaire et 3 relais de la rumeur du puits dans le quartier bas, plus 5 habitants confiés au modèle qui adoptent la cause du bulletin reçu à 81 h.

Lecture : le basculement vient d’abord du bulletin et de son relais dans le quartier haut, pendant que la rumeur du puits progresse en parallèle dans le quartier bas, ce qui empêche l’émergence d’un récit commun. Limite : les relais des habitants à règles utilisent des phrases types, et celle du récit du dispensaire (« Le dispensaire dit que… ») attribue l’information au dispensaire même quand elle circule avant le bulletin, à partir de la soignante. Une seule de ces chaînes passe par un message réellement rédigé par le modèle.


## O/J · OpenJEV pour l’action, modèle local pour le reste (avenant du 18 novembre)

Campagne du [plan](historique/plan_conformite.md#avenant-du-18-novembre-2026--openjev-pour-laction-modèle-local-pour-le-reste), critères fixés avant collecte. Scénario `corvale_divisee`, 18 habitants confiés, mêmes graines. Bras O : OpenJEV 2B choisit l’action seul. Bras J : Gemma 3 1B rédige raison, croyance, message et lieu, puis OpenJEV choisit l’action. Dix runs, tous à 336 pas.

| Par graine (4207, 7301, 16033, 26171, 58757) | A (règles) | O | J |
|---|---|---|---|
| Consensus J1–J7 | 0,412 · 0,379 · 0,438 · 0,395 · 0,412 | identique à A | 0,310 · 0,283 · 0,369 · 0,276 · 0,298 |
| Infections | 39 · 59 · 36 · 50 · 58 | 30 · 48 · 28 · 51 · 46 | 55 · 58 · 58 · 60 · 58 |
| Exactitude finale | 0,50 sur les cinq | 0,50 sur les cinq | 0,57 · 0,58 · 0,63 · 0,62 · 0,62 |
| Décisions OpenJEV appliquées / refusées | — | 504/0 · 504/0 · 472/32 · 474/30 · 504/0 | 504/0 · 504/0 · 504/0 · 503/1 · 504/0 |
| Actions OpenJEV différentes de celle proposée par le rédacteur | — | — | 127 · 137 · 124 · 116 · 125 sur 504 (≈ 25 %) |
| Messages rédigés (fidèles · déformés · vagues) | — | — | 14 (0·11·3) · 19 (15·3·1) · 10 (0·7·2) · 23 (13·2·8) · 27 (16·6·5) |
| Changements de croyance décidés par le modèle | — | — | 8 · 9 · 16 · 12 · 14 |
| Sorties de rôle / textes contrôlés | — | — | 0/518 · 0/523 · 1/515 · 1/527 · 0/531 |
| Durée (s) | 17–19 | 818–1 141 | 1 332–1 838 |

**Différences appariées (J − O, médiane et valeurs) :**

| Contraste | Consensus J1–J7 | Infections | Exactitude finale |
|---|---|---|---|
| J − O | −0,102 (−0,102 · −0,095 · −0,069 · −0,119 · −0,114) | +12 (+25 · +10 · +30 · +9 · +12) | +0,117 |
| O − A | 0,000 sur les cinq | −9 (−9 · −11 · −8 · +1 · −12) | 0,000 |
| J − A | −0,102 | +10 (+16 · −1 · +22 · +10 · 0) | +0,117 |
| J − L (descriptif, modèles différents) | −0,057 | +6 | 0,000 |

**Lecture des critères (seuils : 0,05 de consensus ou 3 infections, même sens dans au moins 4 graines sur 5) :**

- **O − A** : effet observé sur les infections, **moins** d’infections dans 4 graines sur 5 (−8 à −12 ; la quatrième graine, 26171, donne +1). Le consensus ne bouge pas : OpenJEV ne change que les actions, jamais les croyances.
- **J − O** : effet observé sur les trois mesures, dans les cinq graines. Le consensus baisse de 0,07 à 0,12, les infections montent de 9 à 30, l’exactitude monte de 0,07 à 0,13.
- **Attente déclarée : démentie.** Nous attendions un écart d’exactitude seulement, puisque l’action reste choisie par OpenJEV dans les deux bras. Or le rédacteur change aussi les croyances et le consensus, puis OpenJEV lit ces croyances modifiées, y compris la rumeur du puits adoptée par les habitants de bas quartier, et choisit des actions moins prudentes (infections en hausse).
- **J contre les règles (J − A)** : l’effet sur l’exactitude (+0,07 à +0,13) est le même que pour L. Les infections ne sont pas systématiquement différentes (−1 à +22).

**Limites.** Le rédacteur est un modèle de 1 milliard de paramètres : ses messages sont souvent génériques (« je suis ici pour vous protéger »), l’auteur n’a la plupart du temps aucune croyance précise (« inconnue ») alors que le message affirme une cause (d’où 11 messages sur 14 déformés pour la graine 4207), et dix à vingt messages seulement sont écrits par run, contre 200 à 243 pour L. Un seul modèle rédacteur, dix-huit habitants, cinq graines. Le consensus plus bas de J n’est donc pas la preuve qu’un meilleur rédacteur ferait de même. La durée de J (22 à 31 minutes) reste l’ordre de grandeur de la rédaction par modèle local en série, sans parallélisme sur la carte. Données : `results/conformite/divisee-*-O.json` et `*-J.json`, `paired.csv`, textes dans `messages/`.


## E4 · Énergie du GPU (mesure ajoutée le 21 novembre)

Mesure de la puissance du GPU (RTX 5060, `nvidia-smi`, un échantillon par seconde) pendant des runs de **2 jours simulés** (48 pas, soit un septième de l’horizon des campagnes), graine 4207, 60 habitants. L’énergie nette retranche la puissance de repos (modèles chargés, rien en cours) multipliée par la durée. Seul le GPU est mesuré : ni le processeur, ni la mémoire, ni le reste du poste. Une seule graine et un seul run par bras : ces valeurs donnent un ordre de grandeur, pas une dispersion. Script : `experiments/energie.py` ; données : `results/energie/`.

| Bras | Durée | Puissance moyenne | Énergie brute | Énergie nette | Appels de modèle |
|---|---|---|---|---|---|
| A, règles | 2 s | — | 0,01 Wh | ≈ 0 | 0 |
| H, hybride | 22 s | 56 W | 0,31 Wh | 0,21 Wh | 72 |
| G, tout grand | 77 s | 81 W | 1,53 Wh | 1,18 Wh | 240 |
| O, OpenJEV seul | 123 s | 40 W | 1,22 Wh | 0,89 Wh | 72 |
| J, OpenJEV + rédacteur | 199 s | 49 W | 2,42 Wh | 1,88 Wh | 72 |

Lecture : l’hybride dépense environ 80 % d’énergie en moins que « tout grand » (0,31 contre 1,53 Wh brut), cohérent avec la baisse de 70 % des appels et de 76 % de la durée mesurée sur les campagnes de 14 jours. Le rédacteur local double l’énergie d’OpenJEV seul (2,42 contre 1,22 Wh). Les infections de ce court horizon (7 pour H et G, 10 pour A et O, 15 pour J) ne permettent aucune conclusion sur l’apport. Pour un run de 14 jours, les valeurs seraient environ sept fois plus grandes : extrapolation non mesurée.

## E5-bis et C5-bis · campagnes de l’avenant du 21 novembre (graines nouvelles)

Cinq graines nouvelles (3041, 9157, 21839, 34213, 47093), critères fixés dans `plan_conformite.md` avant la collecte. Données dans `results/e5bis/` et `results/c5bis/` (non versionnées).

### E5-bis · H, H2 et G

| Graine | G | H | H2 |
|---|---|---|---|
| 3041 | 51 | 51 | 51 |
| 9157 | 50 | 58 | 50 |
| 21839 | 54 | 60 | 54 |
| 34213 | 48 | 59 | 48 |
| 47093 | 51 | 51 | 51 |

Infections par graine. Le consensus J1–J7 est identique dans les trois bras pour les cinq graines (écart 0).

- **H − G** : écarts 0, +8, +6, +11, 0. Dans 2 graines sur 5 seulement l’écart est d’au plus 3, donc le critère « apport comparable » (au moins 4 sur 5) n’est pas rempli. L’écart de E5 se reproduit (3 graines sur 5 hors seuil ici, 2 sur 5 dans E5, soit 5 sur 10) ; la conclusion de E5 reste « gain de sobriété net, apport non comparable sur l’épidémie ».
- **H2 − G** : écart 0 dans les 5 graines. Avec 18 habitants confiés, tous à Gemma 3 4B, on retrouve exactement les infections de G.
- **Prédiction déclarée (H et H2 se ressemblent)** : **non confirmée**. H2 − H = 0, −8, −6, −11, 0, soit un écart d’au plus 3 dans 2 graines sur 5. L’hypothèse H-E5a (le nombre d’habitants confiés explique l’écart) est donc réfutée sur ces graines : à nombre d’habitants confiés égal, ce sont les 12 habitants confiés à Gemma 3 1B qui coïncident avec les infections supplémentaires de H. Nous n’avons pas testé la cause plus loin (le bras H2 change la taille du modèle des 12 habitants, rien d’autre n’est isolé).
- Que H2 reproduise exactement G alors qu’il confie 42 décisions de moins n’est pas expliqué ici ; c’est une observation, pas une conclusion.

Énergie nette du GPU par run (moyenne sur 5 graines, `power.draw` échantillonné chaque seconde) : G ≈ 8,2 Wh, H2 ≈ 2,8 Wh, H ≈ 1,5 Wh. Appels : 1 680 (G) contre 504 (H, H2).

### C5-bis · P, Pa (0,25 s) et Pb (0,5 s)

| Graine | P | Pa | Pb | Retard Pa (h) | Retard Pb (h) |
|---|---|---|---|---|---|
| 3041 | 56 | 56 | 57 | 6,88 | 3,67 |
| 9157 | 58 | 60 | 60 | 6,97 | 3,74 |
| 21839 | 49 | 57 | 60 | 7,01 | 3,79 |
| 34213 | 55 | 58 | 58 | 6,87 | 3,83 |
| 47093 | 42 | 56 | 56 | 7,01 | 3,85 |

Chaque prédiction est jugée séparément.
1. **Retard de Pb inférieur à celui de Pa d’au moins une heure : confirmée** (5 graines sur 5, environ −3,2 h).
2. **Pb − P plus petit que Pa − P : non confirmée.** Pb − P = +1, +2, +11, +3, +14 ; Pa − P = 0, +2, +8, +3, +14. Pb n’est plus petit dans aucune graine. Réduire le retard de moitié ne réduit pas l’effet sur les infections.
3. **Pa − P d’au moins +3 dans au moins 4 graines : non confirmée.** Pa − P = 0, +2, +8, +3, +14 : 3 graines sur 5. Le critère d’origine de C5 ne se reproduit donc pas à 4 sur 5 ; le signe reste positif ou nul dans les 5 graines.
Le consensus ne bouge dans aucun bras (écart 0).

Lecture honnête : l’asynchrone n’a jamais diminué les infections, et le retard est bien celui prévu, mais l’effet sur les infections est hétérogène (0 à +14) et ne suit pas le retard. Nous ne pouvons pas conclure qu’il dépend de la vitesse du monde.

### Limites
- Le jeu Godot a été lancé à 10 h 57 pendant les premiers runs de E5-bis (graine 3041 : H, H2, peut-être G). Les infections ne dépendent pas de la durée, mais la durée et l’énergie de ces trois runs peuvent être légèrement faussées. Les moyennes d’énergie ci-dessus incluent ces runs ; les autres graines n’ont pas été chevauchées.
- La campagne J4 (rédacteur 4B) n’a pas été lancée.
