# M10 · Rejeu vérifiable de la présentation

Le format `corvale-replay-v1` contient un état initial et les deltas du même protocole WebSocket que le direct. Chaque état reconstruit, courbe comprise, est comparé à son SHA-256 canonique. Un sceau final couvre les métadonnées et tous les deltas. Un fichier tronqué, une rupture de révision ou une divergence de contenu arrête la lecture. Les anciens fichiers de présentation restent lisibles selon leur format historique.

L'archive de démonstration `Corvale_M10.jsonl` couvre les 336 pas de la baseline à règles. Les 337 états reconstruits correspondent aux états originaux. L'empreinte de la série complète est `ad89ebd565b5a8a2772be3ca348d555455b56b448c01f584714ca98442a39ac9`. Le test du lecteur interdit l'ouverture d'une socket pendant la reconstruction. Godot utilise seulement la passerelle locale pour afficher le rejeu.

Depuis la racine du dépôt, démarrer la passerelle et ouvrir Godot dans un autre terminal.

```text
python -B -m backend.api --replay ../Corvale_M10.jsonl
godot --path apps/godot
```

Pour enregistrer une nouvelle présentation, démarrer avec `--journal results/session.jsonl` et laisser la simulation atteindre son terme. Le format conserve la configuration, le corpus, la graine, les empreintes du code et les versions de modèles configurées. Le générateur de qualification est `python -B -m tests.sample_m10 ARCHIVE.jsonl MEMOIRE.sqlite3`.

## Archive d'audit

`Corvale_M10_Audit.zip` réunit `Corvale.jsonl` et `audit.sqlite3` pour la même session. Extraire le ZIP et indiquer le chemin de `Corvale.jsonl` à `--replay`. SQLite conserve les événements source des KPI et la mémoire. Le journal scellé contient les événements observés, les décisions appliquées et les verdicts du validateur. Les lignes d'inférence disponibles incluent le prompt, la réponse brute, l'usage et le statut. Le run de référence utilise les règles. Il contient donc zéro génération. L'archive peut contenir les mémoires privées des personnages simulés.

La reconstruction des trames s'appuie sur les deltas. L'ordre des événements et le sceau couvrant leur contenu sont vérifiés séparément. Le test d'interruption couvre le rejet d'une archive tronquée. La reprise d'un moteur arrêté et l'exécution d'un run hybride archivé restent à qualifier. Les empreintes détectent les divergences accidentelles. Elles ne constituent pas une signature.
