# M06 · Deux modèles locaux à Corvale

La démonstration fait tourner le moteur à règles jusqu'au rendez-vous de décision du jour 4 à 08 h. Elle présente le même bulletin à deux habitants, avec leur profil et les sources retrouvées dans leur mémoire. Le parent transmet la phrase générée au commerçant. La réception est mémorisée et déclenche une décision supplémentaire. Les actions validées sont appliquées pendant le pas du moteur. Les autres habitants suivent leurs règles.

Les deux modèles sont **Gemma 3 1B IT et 4B IT en Q4_K_M**. L'affectation repose sur les responsabilités définies pour ces deux personnages. Le petit modèle incarne une décision courante de boutique. Le grand modèle incarne un référent chargé de recouper les annonces. Les poids, ports, paramètres et empreintes figurent dans `configs/models/llamacpp_m06.yaml`. [Benchmark matériel M00](historique/mesures_m00/README.md).

Les appels sont réservés au bulletin et à la réception du dialogue. Le pilote limite le run à trois tentatives et 3 456 tokens, avec un délai de 30 secondes par tentative. Un appel sans mesure consomme sa réservation. Le cache est limité au run et réutilise uniquement une réponse au même contexte complet. Les traces incluent les sources, la sortie brute disponible, le modèle, l'usage, la latence et les replis. La validation impose les actions permises par le profil et détecte quelques formulations explicites de sortie de rôle. La cohérence du langage s'évalue aussi par lecture humaine.

## Reproduire le pilote

Les deux serveurs locaux llama.cpp utilisent les fichiers GGUF déjà vérifiés lors de M00. Démarrer un processus par modèle avec les paramètres suivants, en adaptant le chemin du poids et le port.

```text
llama-server -m chemin/gemma3-1b.gguf -ngl 0 -t 6 -tb 8 -c 1280 -np 1 --offline --host 127.0.0.1 --port 18891 --no-ui --cache-ram 0
llama-server -m chemin/gemma3-4b.gguf -ngl 0 -t 6 -tb 8 -c 1280 -np 1 --offline --host 127.0.0.1 --port 18892 --no-ui --cache-ram 0
python -B -m backend.agents.demo --database results/m06.sqlite3 --output results/m06.json
```

Le pilote s'exécute en console avec deux profils. La session Godot utilise encore la politique de M05. Le passage à une population hybride complète et la validation des actions avec OpenJEV relèvent des prochains jalons.

## Résultats vérifiés

Au même bulletin, le commerçant a choisi de maintenir sa routine et le parent de s'isoler. Après réception de la phrase du parent, le commerçant a choisi de réduire ses déplacements. Le moteur a appliqué cette décision et avancé au pas 89. Les trois appels réels ont consommé 1 869 tokens. La réponse initiale du 1B prend la forme d'une salutation générique. Le 4B rappelle que le bulletin est fictif dans sa justification. La validation du format et de l'action n'établit donc pas une qualité constante de jeu de rôle. [Trace locale](historique/verification_m06.json).

Avec les deux serveurs arrêtés, le moteur a utilisé les règles et a également atteint le pas 89. Le test unitaire couvre aussi un délai dépassé, une sortie de rôle, un cache exact et l'épuisement du budget. [Trace avec serveurs arrêtés](historique/verification_m06_panne.json).
