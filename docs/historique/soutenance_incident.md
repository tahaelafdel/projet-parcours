# Essai automatisé de secours

Le 15 novembre 2026, un essai a enchaîné les trois situations suivantes sur le poste local.

1. Un broker Kafka isolé a été arrêté. La baseline a terminé 336 pas avec 5 310 messages en attente dans l'outbox. Après redémarrage, la projection a appliqué les 5 310 messages, identifié 50 doublons et placé une entrée invalide en quarantaine. La reconstruction atteint le pas 336.
2. Avec les deux serveurs Gemma arrêtés, le pilote de décision a enregistré deux replis et atteint le pas 89.
3. Les ports d'inférence et Kafka du test étant fermés, Godot 4.4.1 en mode headless a chargé le rejeu local et atteint le pas 2 avec sa courbe.

Les composants ont été testés successivement dans un essai automatisé. Cette procédure qualifie les chemins de reprise et le rejeu. Elle ne remplace pas une répétition interactive complète de soutenance.

Les traces `verification.json`, `modele.json` et `godot.txt` sont réunies dans l'archive `Corvale_M14_Incident.zip`. Les commandes et explications des flux sont dans [le guide Kafka](../contrat_evenements.md), [le guide modèle](../modeles_m06.md) et [le guide de rejeu](../rejeu_m10.md).
