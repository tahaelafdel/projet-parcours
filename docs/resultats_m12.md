# M12 · Contraste sur la date du bulletin

Le plan expérimental fixe cinq graines et deux dates du même bulletin dans Corvale, à paramètres et politique à règles identiques. Chaque dossier de run contient le journal scellé, le fichier SQLite d’audit et la durée murale. Le manifeste indique le commit de référence et les empreintes des fichiers utilisés dans l’arbre de travail.

Pour relire les dix journaux et régénérer les tableaux, utiliser `python -B -m experiments.analyze`. La commande `python -B -m experiments.figure results` régénère le PNG avec Pillow. Les durées sont relues depuis les métadonnées de collecte. L’énergie et la latence d’inférence sont laissées vides. Le moteur utilisait uniquement les règles dans ces deux conditions.

La dispersion entre graines décrit la variabilité du scénario. Les différences appariées décrivent l’effet du déplacement du bulletin pour une même graine. Ces runs ne contiennent aucun artefact d’inférence LLM. Les bras hybrides, la comparaison synchrone/asynchrone et les ablations restent à collecter. Les résultats décrivent les règles de ce monde fictif.

H1 est non soutenue (0 paire sur 5). L’exactitude moyenne de J5 à J7 vaut 50 % dans les dix runs. Pour chacune des cinq graines, les deux dates donnent exactement le même cumul de contacts sur cette fenêtre et le même cumul d’infections à J14. Dans chaque condition, le cumul moyen d’infections est de 47,8 (écart-type 10,57, étendue 36–59) et celui des contacts J5–J7 de 3 555,2 (écart-type 111,32). La variation entre graines est observable malgré les différences appariées nulles. Les journaux confirment que les deux dates ont bien été exécutées. La fenêtre principale commence après les deux bulletins et ne renseigne pas sur les effets transitoires antérieurs.
