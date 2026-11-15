# M12 · Qualification du bras hybride synchrone

L’allocation reprend les quotas par profil de Corvale. Dans chaque profil, le tri suit le suffixe numérique, puis donne priorité au quartier haut pour les suffixes impairs et au quartier bas pour les pairs. Les premières places reviennent à Gemma 4B, les suivantes à Gemma 1B. Les autres agents suivent les règles.

À 8 h et 16 h simulées, chacun des 18 agents affectés à un modèle dispose d’une tentative. Une file par modèle soumet les requêtes en série au serveur correspondant. Les deux files progressent en parallèle. Le moteur synchrone avance une fois les deux files terminées. Le délai par tentative est de huit secondes à partir de sa soumission. Le contexte conserve la recherche de trois souvenirs au plus. Le validateur du moteur et le repli à règles s’appliquent à chaque proposition.

Le pilote utilise la graine 4207 pendant 24 heures, soit 24 tentatives Gemma 1B et 12 tentatives Gemma 4B. Il sert à contrôler l’allocation, la couverture, les erreurs et le rejeu. La comparaison H3 exige cinq paires de 336 heures avec au moins 80 % d’applications valides par taille et par run. La cadence asynchrone et les ablations restent à qualifier séparément.

Le pilote a exécuté et appliqué les 36 décisions en 59,30 s, sans rejet ni délai dépassé. Les 25 états se reconstruisent à l’identique. Le journal pilote contient les empreintes du moteur. Les runs longs enregistrent aussi les empreintes du lanceur et de la matrice.

```text
python -B -m experiments.run_hybrid results/m12-hybrid-pilot --seed 4207 --pilot
```

La collecte principale reprend les cinq graines M00 dans l’ordre 4207, 7301, 16033, 26171 et 58757. Chaque dossier `results/runs/B-<seed>` contient le journal scellé, la base d’audit et le bilan du run. Les témoins correspondants sont dans `results/runs/A-<seed>`. Depuis la racine, `python -B -m experiments.analyze_hybrid` lit les paires scellées et produit les tableaux par graine, les différences et la dispersion. `python -B -m experiments.figure results` trace le consensus apparié avec les seuils de ±5 points. Les sorties partielles indiquent le nombre de paires admissibles. H3 reste non évaluable tant qu’il en manque.

Pour H3, le consensus moyen J1–J7 est la moyenne des sept valeurs de fin de journée. L’analyse distingue les tentatives, les décisions appliquées et les replis. Le coût observé comprend la durée, la latence et les tokens disponibles. La collecte principale utilise le moteur en console avec deux serveurs préchargés. L’énergie reste vide si elle n’a pas été mesurée.

## Résultats des cinq paires

Les cinq paires sont admissibles. Chaque run hybride a appliqué 504 décisions sans repli ni dépassement de délai et passé le contrôle de rejeu de ses 337 états. Les empreintes du moteur, du corpus et des modèles concordent sur la campagne. Le manifeste donne le commit de référence et les empreintes des fichiers effectivement exécutés.

H3 n’est pas soutenue. Le consensus moyen J1–J7 est de 31,67 % dans les dix runs, soit zéro paire au seuil préenregistré de cinq points de pourcentage. Le nombre d’infections simulées est inférieur sous hybride pour quatre graines et supérieur pour une. Il passe en moyenne de 47,8 sous règles (écart-type 10,57) à 40,2 sous hybride (écart-type 11,95). Les différences appariées hybride moins règles sont −8, −12, −12, +4 et −10. Le run hybride dure en moyenne 14 min 10 s contre 9,12 s sous règles.

L’appariement maintient le scénario et la graine. La dispersion entre graines et l’inversion d’une différence appariée montrent que l’écart d’infections dépend de la réalisation simulée. Le contraste combine les générations, leur contexte et la politique hybride. En l’absence d’ablations ou de répétitions d’inférence à graine identique, l’effet propre du retrieval et la variabilité du modèle restent indéterminés. L’énergie de ces runs n’a pas été mesurée.

La régénération à partir des journaux a reproduit les trois CSV et la figure à l’identique. Le ZIP contient les dix journaux du contraste A–B et a passé le contrôle d’intégrité.
