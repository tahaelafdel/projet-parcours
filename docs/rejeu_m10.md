# M10 · Rejeu vérifiable de la présentation

Le format `corvale-replay-v1` contient un état initial et les deltas du même protocole WebSocket que le direct. Chaque état reconstruit, courbe comprise, est comparé à son SHA-256 canonique. Un sceau final couvre les métadonnées et tous les deltas. Un fichier tronqué, une rupture de révision ou une divergence de contenu arrête la lecture. Les anciens fichiers de présentation restent lisibles selon leur format historique.

L'archive de démonstration `Corvale_M10.jsonl` couvre les 336 pas de la baseline à règles. Les 337 états reconstruits correspondent aux états originaux. L'empreinte de la série complète est `ad89ebd565b5a8a2772be3ca348d555455b56b448c01f584714ca98442a39ac9`. Le test du lecteur interdit l'ouverture d'une socket pendant la reconstruction. Godot utilise seulement la passerelle locale pour afficher le rejeu.

Depuis la racine du dépôt, démarrer la passerelle et ouvrir Godot dans un autre terminal.

```text
python -B -m backend.api --replay data/replays/Corvale_M10.jsonl
godot --path apps/godot
```

Pour enregistrer une nouvelle présentation, démarrer avec `--journal results/session.jsonl` et laisser la simulation atteindre son terme. Le format conserve la configuration, le corpus, la graine, les empreintes du code et les versions de modèles configurées. Le générateur de qualification est `python -B -m tests.sample_m10 ARCHIVE.jsonl MEMOIRE.sqlite3`.

## Archive d'audit

`Corvale_M10_Audit.zip` réunit `Corvale.jsonl` et `audit.sqlite3` pour la même session. Extraire le ZIP et indiquer le chemin de `Corvale.jsonl` à `--replay`. SQLite conserve les événements source des KPI et la mémoire. Le journal scellé contient les événements observés, les décisions appliquées et les verdicts du validateur. Les lignes d'inférence disponibles incluent le prompt, la réponse brute, l'usage et le statut. Le run de référence utilise les règles. Il contient donc zéro génération. L'archive peut contenir les mémoires privées des personnages simulés.

La reconstruction des trames s'appuie sur les deltas. L'ordre des événements et le sceau couvrant leur contenu sont vérifiés séparément. Les empreintes détectent les divergences accidentelles. Elles ne constituent pas une signature.

## Qualification hybride

`Corvale_M10_Gemma.zip` contient un run de 336 pas, avec deux décisions Gemma 1B acceptées aux heures 40 et 64 et une décision Gemma 4B acceptée à l'heure 88. Les 337 états et leurs KPI correspondent aux originaux, avec l'empreinte de série `058f259aa8efa52f233d00bb23339cede1f74904b8061f58d491623cff4813e0`. Gemma 1B et 4B ont ensuite été arrêtés, puis le conteneur Kafka du projet a été arrêté. Godot 4.4.1 a atteint le pas 2 avec sa courbe de KPI via la seule passerelle locale. Kafka a été redémarré après le test.

Le journal inclut le commit de référence si Git est disponible, les empreintes des fichiers Python réellement lus sur disque, les configurations du run, de la carte et des modèles, les profils, la graine et le corpus. Le commit de référence peut précéder les modifications locales du code. Pour produire une archive avec les deux modèles déjà actifs, ajouter `--hybrid` à la commande du générateur et fournir le chemin du ZIP en troisième argument. Le pilote soumet au plus trois demandes par run et deux par personnage.

## Rapport d'incidents

| Cas | Résultat vérifié | Trace |
| --- | --- | --- |
| Entrée invalide ou doublon Kafka | La qualification du broker a compté 50 doublons et 1 entrée invalide. Les tests vérifient aussi la quarantaine persistante. | [Preuve Kafka](historique/verification_m03.json), [tests](../tests/test_m03.py) |
| Arrêt forcé du backend après un pas | Le rejeu refuse le journal sans sceau final. | [Test de sous-processus](../tests/test_replay_m10.py) |
| Modèle indisponible, timeout, action hors rôle et réponse non structurée | Quatre propositions rejetées sans application. Le prompt et la réponse brute disponible restent consultables. | [Tests d'inférence](../tests/test_replay_m10.py), [test du repli](../tests/test_m07.py) |
| Run hybride complet | 3 propositions acceptées, 0 timeout, 0 décision rejetée. | Entrées `inference` du JSONL, avec `status`, `effective_at` et `evidence` |

En direct avec les modèles locaux, `GET /causality` expose les compteurs et le journal. Dans l'archive, les lignes `inference` permettent de compter les verdicts par statut après arrêt des services.
