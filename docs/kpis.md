# FIÈVRE GRISE — Dictionnaire des KPI M00 v1.0.0

Le **contexte commun** est le récit partagé sur la cause, la gravité et le geste jugé approprié. Il peut être faux. `cause_presumee` ∈ {`contact_rapproche`, `puits`, `maladie_inventee`, `inconnue`} ; `gravite_percue` ∈ {`faible`, `moderee`, `forte`, `inconnue`} ; `geste_preconise` ∈ {`maintenir`, `reduire`, `isoler`, `indecis`}. La `confiance_dispensaire` est un score individuel de 0 à 1, initialisé par quartier. L'`intention_precaution` ∈ {`maintenir`, `reduire`, `isoler`, `indecise`} représente ce que l'agent prévoit de faire pour lui-même. Conserver l'action appliquée séparément : un commerçant peut croire au risque et recommander l'isolement tout en ouvrant sa boutique.

## KPI principal : émergence précoce d'un récit commun

À la clôture de chaque jour, pour chaque récit complet `r = (cause, gravité, geste)`, calculer `p_d(r) = n_d(r) / N`. Le score de consensus est `C_d = max_r p_d(r)` (0 si aucun récit complet). Les indécis, les observations absentes et tous les autres récits restent dans le dénominateur `N`. Pour chaque quartier `q`, `p_q,d(r) = n_q,d(r) / N_q`. `J0` désigne l'instant initial avant toute diffusion ; `J1` à `J14` désignent les clôtures. Un récit manquant ou incomplet ne peut pas être dominant. Une égalité en tête ne qualifie aucun récit.

Préenregistrement : `E = 1` si un même récit, dominant sans égalité, remplit **toutes** les conditions sur trois clôtures consécutives terminant au plus tard à `J7` :

1. `p_0(r) < 0,70` et `p_d(r) ≥ 0,70` à chacune des trois clôtures.
2. `p_q,d(r) ≥ 0,60` dans chaque quartier à chacune des trois clôtures.
3. Dans chaque quartier, au moins un habitant a acquis ce récit depuis J0 après une réception interpersonnelle antérieure, avec identifiants de la réception et du changement de croyance reliés. À la première clôture de la fenêtre, ces deux habitants soutiennent encore le récit. Une diffusion de bulletin par la ville ne suffit pas à ce test ; le bulletin peut être relayé par un autre habitant. La condition atteste une chaîne enregistrée, sans établir à elle seule un effet causal.

Sinon `E = 0` pour un run complet avec données observables. Une trace technique manquante rendant les critères indécidables donne `NA` et un incident, pas `E = 0`. Publier `E`, le premier jour de confirmation, le récit, `C_d`, les parts par quartier et le motif de non-qualification. Les seuils définissent une majorité nette, distribuée et durable ; J7 est la moitié de l'horizon. Ce sont des choix d'analyse internes, figés avant la collecte, sans portée sanitaire. Cas exclus : accord initial, alignement sans échanges traçables, polarisation géographique, pic isolé, changement du récit dominant, convergence trop tardive ou absence de diffusion. Sans échange enregistré mais avec une trace complète, la condition 3 échoue normalement.

**Exemple artificiel :** deux quartiers de cinq habitants. Aucun soutien à J0. J3–J5 : quatre par quartier adoptent le récit `(puits, moderee, reduire)`, avec au moins un relais attribué dans chaque quartier. `C_d = 8/10 = 0,80`, parts locales `4/5`, `E = 1` à J5, bien que l'exactitude de la cause soit nulle si les deux autres restent indécis. **Contre-exemple :** les mêmes huit habitants et parts locales ne convergent qu'à partir de J6 ; la troisième clôture est J8 et `E = 0`. Les tests vérifient aussi le cas d'un accord identique sans relais et celui d'une majorité à l'échelle de la ville qui masque la division des quartiers.

## Mesures secondaires

| Mesure | Calcul par run | Sources attendues |
|---|---|---|
| Exactitude de la cause | Part de la population dont `cause_presumee` correspond à la vérité du scénario ; indécis au dénominateur. Trajectoire quotidienne. La gravité perçue est publiée à part. | État initial, changements de croyance, configuration. |
| Infections cumulées | Habitants distincts infectés au moins une fois, dont les deux cas initiaux ; nombre et fraction de N à J14. | État initial et entrées S→E ou S→I. |
| Pic infectieux | Maximum de `I(t)/N` aux pas horaires, et premier instant du maximum. | Changements d'état sanitaire. |
| Contacts | Un contact = une paire non ordonnée présente au même lieu et au même pas horaire ; compter une fois par paire et par pas, y compris au domicile. Total et moyenne par jour. | Contacts physiques appliqués. |
| Décisions d'isolement et précautions | Compter les décisions d'isolement appliquées, les résidents uniques concernés et la fraction de décisions avec réduction ou isolement ; dénominateur = décisions appliquées. Intention seule exclue. | Décisions et actions appliquées. |
| Délai information→comportement | Par habitant, depuis la première réception du bulletin jusqu'au premier changement appliqué de catégorie de précaution qui cite ce bulletin. Rapporter médiane descriptive parmi les transitions, fraction sans transition et délai restreint à 72 h (72 si aucune transition dans la fenêtre), avec couverture des destinataires. Si pas de réception, délai individuel absent et habitant compté dans la non-couverture. | Réception, décision et action liées. |
| Divergence entre quartiers | `abs(p_haut,d(r*) − p_bas,d(r*))`, récit dominant de la ville (NA en cas d'égalité ou d'absence). Publier aussi les parts locales par récit. | Croyances et quartier de résidence. |
| Activité des commerçants | Ouvertures = jours-commerçant où le commerce ouvre ; dénominateur = commerçants × 14. Compter aussi les déplacements effectivement réalisés. | Ouvertures et déplacements appliqués. |
| Diversité des réponses | Entropie de Shannon normalisée par `log(3)` des décisions valides `maintenir`, `reduire`, `isoler` aux rendez-vous de décision communs ; NA si aucune décision. | Décisions valides. |
| Retournements de croyance | Changement d'un récit complet à un récit complet différent, en comparant aux derniers récits complets connus ; nombre par résident-jour. Rapporter en parallèle la couverture des récits complets. | Séquence de croyances par agent. |
| Cohérence des décisions | Fraction des décisions qui respectent les règles de temps, d'accès aux informations et d'actions autorisées sur l'ensemble des décisions proposées ; publier les replis séparément. | Propositions, validations et motifs. |
| Coût | Appels tentés et réussis par modèle, tokens entrée/sortie, temps réel par décision et par run, joules et CO₂e si mesurables (périmètre et méthode CodeCarbon). Absence de mesure = NA. | Télémétrie des inférences et de la machine. |

Pour chaque point KPI, conserver la version de la formule, la fenêtre en temps simulé et les événements sources. Une réception de message et un contact physique sont deux événements différents ; une corrélation temporelle ne suffit pas à attribuer l'effet au message.
