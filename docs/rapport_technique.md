# FIÈVRE GRISE · Rapport technique et scientifique

## Objectif et périmètre

Corvale est une ville fictive de deux quartiers. Le projet étudie l'apparition d'un récit partagé et les comportements d'une population dans une simulation d'épidémie. Le modèle de référence est un SEIR spatial horaire. Les contacts résultent de la présence des habitants au même lieu. Les paramètres sont des choix de simulation et ne servent pas à prévoir une épidémie réelle.

Le moteur Python calcule les déplacements, les messages, les croyances et les transitions de santé. Une mémoire locale filtre les documents selon leur propriétaire et leur date. Les modèles Gemma 3 1B et 4B proposent des décisions structurées. Un validateur vérifie le temps, la version du monde et les actions permises. Les règles assurent le repli. Godot visualise la carte, les habitants et les indicateurs. Kafka et SQLite assurent la conservation et la projection du flux de la baseline instrumentée. [Architecture et flux](architecture.md).

## Méthode expérimentale

Le [protocole M00](scientific_protocol.md) fixe six hypothèses, les deux quartiers, les règles de comparaison et les graines 4207, 7301, 16033, 26171 et 58757. Le scénario principal utilise 60 habitants pendant 14 jours simulés. Le contraste A/B compare les règles à une politique hybride de 42 agents à règles, 12 agents Gemma 1B et 6 agents Gemma 4B.

Le consensus mesure la part de la population partageant le récit complet dominant. L'indicateur d'émergence exige un récit majoritaire durable, présent dans les deux quartiers et relié à des transmissions interpersonnelles. Une convergence peut concerner un récit faux. Les autres indicateurs incluent exactitude, infections, contacts, précautions, délais et coûts. [Définitions et seuils](kpis.md).

## Résultats observés

Les cinq paires A/B synchrones sont admissibles. Chacun des cinq runs hybrides a appliqué 504 décisions. Le consensus moyen sur J1–J7 est de 31,67 % dans les deux conditions pour chaque graine. L'hypothèse H3 n'est donc pas soutenue. Les différences appariées d'infections hybride moins règles sont −8, −12, −12, +4 et −10. Les moyennes sont 47,8 sous règles et 40,2 sous hybride. Ces différences ne séparent pas l'effet du modèle de celui du retrieval ni des autres choix de politique. [Données et dispersion](experiment_hybrid_m12.md).

Le bulletin anticipé de J4 à J2 ne modifie ni le consensus ni les contacts de la fenêtre étudiée sur les cinq graines. Cet essai ne mesure pas les effets transitoires antérieurs à la fenêtre. [Contraste bulletin](resultats_m12.md).

Le pilote sync/async avec deux agents sur cinq graines montre dix réponses asynchrones devenues périmées et dix réponses synchrones acceptées. Le délai restreint à 72 heures a été calculé dans un pilote prolongé. Les actions LLM ne portent pas encore la même lignée causale que les décisions à règles. Le contraste complet H5 reste ouvert. [Méthode et limites](experiment_async_m12.md).

## Performances, énergie et robustesse

Les runs hybrides synchrones ont duré 850,13 s en moyenne contre 9,12 s pour les baselines correspondantes. Les cinq runs longs ne comportent pas de mesure d'énergie. Les mesures CodeCarbon de pilotes couvrent la machine et comprennent des estimations CPU et RAM. Le pays Maroc est une hypothèse de calcul fondée sur le fuseau du poste. [Coûts et périmètre carbone](sobriete_m11.md).

Les essais à 20, 60 et 120 habitants ont mesuré la baseline, la publication et la projection Kafka, ainsi que la réception des KPI dans Godot. En fonctionnement simultané, la médiane entre enregistrement d'un événement et projection de l'indicateur de fin de pas augmente de 7,72 s à 20 habitants à 30,14 s à 120. La réception dans Godot est mesurée séparément. Un seul passage par taille ne permet pas de quantifier la dispersion. [Mesures de charge](charge_m13.md).

Les essais d'incident couvrent le timeout d'un agent, l'indisponibilité de modèle, les doublons, les entrées invalides et la coupure Kafka. Une archive scellée de 337 états est lisible sans inférence ni Kafka. [Incidents](incidents_m13.md) · [Rejeu](rejeu_m10.md).

## Validité et travaux ouverts

Le retrieval a été évalué sur huit requêtes internes et les prompts ont été testés contre plusieurs fuites privées ou temporelles. La connaissance et les réponses des modèles restent sensibles au contexte et au gabarit. Le plafond de sortie structurée a été réduit après un pilote de 36 décisions. Les runs M12 publiés utilisent la version antérieure du prompt et du plafond. [Audit](audit_memoire_m13.md) · [Réglages](reglages_m13.md).

L'ablation RAG est faite sur cinq graines (aucun effet mesuré sur les retournements de récit ni sur la couverture, [détail](experiment_rag_m12.md)). OpenJEV 2B est installé et benchmarké sur trois cas annotés ([détail](actions_m07.md)). Les ablations OpenJEV et hybride contre tout grand, planifiées et pilotées sur 24 heures ([OpenJEV](experiment_openjev_m12.md), [taille](experiment_size_m12.md)), n'ont pas été exécutées sur runs complets : la décision de ne pas les lancer est celle de l'auteur du projet, pour des raisons de temps de calcul. La comparaison asynchrone longue ne tranche pas H5 (deux habitants pilotés sur soixante). L'installation complète à froid sur une seconde machine et la répétition interactive de soutenance restent ouvertes. La [matrice A1–F6](tracabilite.md) distingue les preuves de pilote des exigences encore partielles.
