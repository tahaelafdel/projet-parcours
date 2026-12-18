# M13 · Incidents et reprise

| Incident | Essai et observation | Preuve |
| --- | --- | --- |
| Pic d'événements | L'outbox de 120 habitants a publié 66 063 messages en 17,01 s vers un broker isolé. Le consommateur a projeté les 66 063 messages en 134,67 s, sans doublon ni message invalide. | [Mesure et méthode](charge_m13.md) |
| Agent silencieux | Un fournisseur simulé reste bloqué. Un second répond et sa décision est appliquée. La simulation avance au pas suivant et le délai dépassé est compté. | [Test d'intégration](../../tests/test_incident_m13.py) |
| Compteurs consultables | Après l'incident, `GET /causality` renvoie un timeout et une décision écartée. | [Test d'intégration](../../tests/test_incident_m13.py) |
| Modèle indisponible ou sortie inexploitable | Les propositions invalides ou en échec sont rejetées et les règles assurent le repli. Le test vérifie aussi que le prompt reste disponible dans le journal quand il existe. | [Tests M10](../../tests/test_replay_m10.py) · [Pilote M06 sans serveur](verification_m06_panne.json) |
| Doublon ou message invalide | La projection déduplique une livraison répétée et place les messages incohérents en quarantaine. | [Tests M03](../../tests/test_m03.py) · [Qualification Kafka](verification_m03.json) |
| Backend interrompu | Un processus interrompu laisse un journal sans sceau, que le lecteur refuse. | [Tests M10](../../tests/test_replay_m10.py) |

Les incidents du fournisseur silencieux sont simulés en mémoire. Le test de pic est une publication rapide d'événements déjà produits. Ces vérifications ne constituent pas encore un essai complet de soutenance combinant Godot, Kafka et les modèles réels dans une même session.

Un essai automatisé complémentaire a vérifié successivement la coupure Kafka, le repli sans serveur Gemma et le rejeu dans Godot. Une répétition interactive demeure à faire. [Essai de secours](soutenance_incident.md).

Après la correction des prompts, la suite de 33 tests a réussi dans l'environnement Python vierge. Elle comprend les tests d'indicateurs d'émergence, de causalité du bulletin et du flux KPI. L'archive M10 à règles a été reconstruite sur ses 337 états avec la même empreinte de série. Le pilote M13 a également vérifié 36 propositions des deux modèles réels et le rejeu de ses 25 états. Ces vérifications n'établissent pas l'équivalence des décisions LLM avec les prompts de l'ancienne campagne M12.
