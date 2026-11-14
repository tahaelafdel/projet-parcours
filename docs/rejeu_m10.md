# M10 · Rejeu vérifiable de la présentation

Le format `corvale-replay-v1` contient un état initial et les deltas du même protocole WebSocket que le direct. Chaque état reconstruit, courbe comprise, est comparé à son SHA-256 canonique. Un sceau final couvre les métadonnées et tous les deltas. Un fichier tronqué, une rupture de révision ou une divergence de contenu arrête la lecture. Les anciens fichiers de présentation restent lisibles selon leur format historique.

L'archive de démonstration `Corvale_M10.jsonl` couvre les 336 pas de la baseline à règles. Les 337 états reconstruits correspondent aux états originaux. L'empreinte de la série complète est `ad89ebd565b5a8a2772be3ca348d555455b56b448c01f584714ca98442a39ac9`. Le test du lecteur interdit l'ouverture d'une socket pendant la reconstruction. Godot utilise seulement la passerelle locale pour afficher le rejeu.

Depuis la racine du dépôt, démarrer la passerelle et ouvrir Godot dans un autre terminal.

```text
python -B -m backend.api --replay ../Corvale_M10.jsonl
godot --path apps/godot
```

Pour enregistrer une nouvelle présentation, démarrer avec `--journal results/session.jsonl` et laisser la simulation atteindre son terme. Le format conserve la configuration, le corpus, la graine, les empreintes du code et les versions de modèles configurées. Le générateur de qualification est `python -B -m tests.sample_m10 ARCHIVE.jsonl MEMOIRE.sqlite3`.

Le rejeu vérifié porte sur le journal de présentation. La réunion du journal d'événements SQLite, des prompts et réponses d'inférence et des incidents dans la même archive reste ouverte. Le test d'interruption porte sur le rejet d'une archive tronquée. La reprise d'un moteur arrêté reste à qualifier.
