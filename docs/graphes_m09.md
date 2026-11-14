# M09 · Graphes et émergence

NetworkX 3.5 construit un multigraphe physique non orienté et un multigraphe orienté des réceptions de messages. Chaque arête physique représente un contact au pas indiqué. Chaque arête informationnelle conserve le message, l'émetteur, le destinataire, le pas d'envoi et de réception, et la confiance attribuée. Les bulletins émis par une institution restent distincts des relais entre habitants. Pour une rumeur reçue via plusieurs voisins, le moteur attribue le relais au premier émetteur dans l'ordre des identifiants.

Le HUD distingue consensus, exactitude, part cumulée de décisions avec précaution, écart entre quartiers et émergence précoce. Les pointillés orange indiquent les contacts à risque. Les lignes cyan indiquent les relais. L'émergence suit les trois clôtures et les seuils M00. Le scénario artificiel de qualification confirme l'émergence à J5 malgré une exactitude nulle. Les cas de consensus faible, tardif ou dépourvu de relais restent négatifs.

La session interactive conserve les événements d'entrée des indicateurs dans SQLite. Le lien `receipt_id` relie une croyance à une réception observée. Il permet l'audit de la règle simulée. Une mesure au pas donné référence le préfixe complet de ses entrées. État initial et configuration de vérité sont l'entrée zéro.

```sql
SELECT e.*
FROM metric_lineage AS m
JOIN graph_events AS e ON e.run_id = m.run_id AND e.id <= m.through_id
WHERE m.run_id = :run_id AND m.tick = :tick
ORDER BY e.id;
```

Le passage positif et les contre-exemples sont des tests synthétiques du calcul Python. Le test Godot couvre une session Corvale et l'intégration du HUD. La démonstration live d'un cas positif et d'un cas négatif, le taux de contacts, le délai information→action avec citation explicite, et la recherche d'échanges précédant un saut de consensus restent ouverts. Le HUD et les graphes sont alimentés par la passerelle interactive. L'acheminement de ces nouveaux indicateurs dans la projection Kafka reste à intégrer.
