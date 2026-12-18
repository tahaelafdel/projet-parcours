# M04 · Corvale dans Godot

## Démonstration

Depuis la racine du projet, installer les dépendances du fichier `requirements.lock`, puis démarrer FastAPI. Le serveur commence en pause.

```text
python -B -m backend.api --record results/corvale-direct.jsonl
godot --path apps/godot res://Main.tscn
```

Choisir **Quartier bas**, puis cliquer sur un habitant de la carte ou le choisir dans l'inspecteur. Le commerçant `commercant_quartier_bas_01` reçoit la rumeur de la démonstration. Cliquer sur **Injecter la rumeur**, puis **Démarrer**. Le premier pas applique la commande. L'inspecteur affiche le message reçu, sa source et la cause retenue par l'habitant. À partir de 08 h, il affiche aussi la dernière règle appliquée et sa justification. Le bulletin et la fermeture du marché utilisent le même mécanisme. Les trois interventions sont autorisées dans le scénario Corvale, et les interventions en attente prennent effet au prochain pas.

Le HUD affiche l'horloge simulée, la population et les états S/E/I/R. Le consensus correspond à la part de la population qui partage le récit complet le plus fréquent. L'indicateur d'émergence précoce du protocole scientifique reste distinct. Les courbes et la carte sont actualisées depuis la même révision. Les pointillés relient les contacts entre un habitant infectieux et un susceptible. Les anneaux distinguent message, changement de croyance et exposition. Les coordonnées et identifiants de carte viennent du monde Python.

Pour revoir la scène, arrêter le serveur d'enregistrement puis lancer la lecture. La même scène Godot accepte les snapshots et deltas enregistrés. Le mode lecture affiche les commandes de scénario désactivées. La pause et les vitesses ×1, ×2 et ×4 sont disponibles dans les deux modes.

```text
python -B -m backend.api --replay results/corvale-direct.jsonl
godot --path apps/godot res://Main.tscn
```

## Passerelle et vérifications

`GET /health` indique la session, le mode, l'heure simulée et la révision. `/stream` envoie un snapshot complet à chaque connexion, puis des deltas qui nomment leur révision de départ. Une révision incompatible entraîne une reconnexion côté Godot. `POST /commands` accepte seulement le nom d'une commande autorisée et, pour la vitesse, une valeur parmi 1, 2 et 4. Le moteur Python applique les changements. Le lanceur écoute sur `127.0.0.1`. [FastAPI WebSocket](https://fastapi.tiangolo.com/advanced/websockets/) · [Godot 4.4 WebSocketPeer](https://docs.godotengine.org/en/4.4/classes/class_websocketpeer.html).

La passerelle lit directement les événements du moteur Python local. Le chemin SQLite/Kafka de M03 reste disponible via la commande `baseline --database`. Les souvenirs consultables sont les quatre dernières réceptions de l'habitant. M05 porte sur la mémoire persistante et le retrieval. La lecture M04 restitue un enregistrement de l'affichage. La qualification du rejeu à partir du journal canonique appartient à M10. Les commandes manuelles font de la session M04 une démonstration interactive, hors de la campagne scientifique.

Le test Python vérifie les commandes refusées, le delta après intervention, le snapshot après reconnexion et la lecture du même enregistrement. La vérification Godot lance la scène, sélectionne le commerçant, injecte une rumeur, attend sa décision, coupe le WebSocket et attend un nouveau snapshot cohérent. Elle a réussi en direct au pas 10 et en lecture au pas 9. Le consensus affiché dans cet exemple passe de 1,7 % à 10 %. Les captures ont été produites avec Godot 4.4.1 sous Windows. Le fichier `Corvale_M04_Demo.jsonl` livré à côté du bundle contient les 12 premières heures simulées.

Pour relancer la vérification Godot sur une session neuve, utiliser `godot --path apps/godot --script res://VerifyM04.gd`. Ajouter `-- CHEMIN_CAPTURE.png` pour écrire une capture dans un chemin local. Le script choisit automatiquement le parcours correspondant au mode annoncé par la passerelle.
