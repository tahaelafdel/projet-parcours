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

Le taux de contacts est le total de paires par jour simulé écoulé. Le délai bulletin → comportement est compté lorsque le changement d'action cite, via la règle de croyance, la première réception du bulletin. La médiane porte sur les transitions observées dans les 72 h. La moyenne restreinte attribue 72 h aux absences de réponse dans les fenêtres complètes. Le nombre de destinataires et le nombre de fenêtres sans réponse sont conservés séparément.

Lors d'une progression de consensus d'au moins 15 points, le KPI consigne les identifiants des réceptions reliées aux croyances mises à jour depuis le point précédent. Ces éléments sont des pistes d'audit et ne constituent pas une preuve causale.

La qualification locale fait passer deux scénarios synthétiques de 60 habitants par le WebSocket et le HUD Godot. Le même récit atteint 80 % avec un relais interpersonnel dans chaque quartier ou avec une diffusion institutionnelle seule. Le premier doit afficher une émergence à J5, le second une absence d'émergence à J7. Chaque verdict pointe vers un préfixe de 96 événements, en plus de l'état initial. La simulation interactive ordinaire reste accessible sans ce script de qualification.

Le HUD M09 est alimenté par la passerelle interactive et la projection Kafka de M08 reste limitée à sa série sanitaire.
