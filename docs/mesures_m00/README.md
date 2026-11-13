# Mesures M00 — Enveloppe locale Gemma 3

**Machine mesurée :** Windows x64, Intel Core i5-13400F (16 processeurs logiques), 32 606 Mio de RAM visibles. GeForce RTX 5060 (8 151 Mio), inutilisée par ce moteur. Serveur local llama.cpp intégré à Docker Desktop, version affichée `1 (ac4cdde)`, sans lancement du moteur Docker. CPU uniquement : 6 fils de génération, 8 pour les lots, une requête à la fois, contexte de 1 280 tokens, cache interrequêtes désactivé. Les deux modèles sont restés chargés sur la machine et les requêtes ont été exécutées en série.

| Modèle | Quantification | SHA-256 du poids GGUF |
|---|---|---|
| Gemma 3 1B IT | Q4_K_M | `2f8c3d137f2496dcb4019e17a50f2974b89c1be1a742db3c80cc86f91cafeeef` |
| Gemma 3 4B IT | Q4_K_M | `f06e91e18fc74295d0c781bf91622508c75655e2c18ed869d52447ffe1e667e1` |

Poids extraits des couches `application/vnd.ollama.image.model` des archives `gemma3-1b.tar` et `gemma3-4b.tar` ; octets et empreintes vérifiés contre les manifestes. Le projecteur visuel du 4B n'est pas utilisé. Empreintes du moteur : `com.docker.llama-server.exe` `7a78a9e5b780718681b9b2437b167891623baf750f17a6e8df40be3d2cc56763` ; `llama-server-impl.dll` `9eaaf980e656cf66146cc08e94db7facdfd458548d32ee03d91856b9da41c293`.

| Modèle | Lancement → prêt | Premier appel | p95 à chaud | Débit moyen en charge | Mémoire crête |
|---|---:|---:|---:|---:|---:|
| Gemma 3 1B | 57,38 s | 0,91 s | 9,07 s (48 appels) | 30,39 tokens/s | 1 028 Mio |
| Gemma 3 4B | 2,74 s | 1,88 s | 24,56 s (24 appels) | 9,28 tokens/s | 4 337 Mio |

Les quatre vagues complètes durent de 52,60 à 53,86 s. Le premier chargement 1B est atypique : le serveur déclare être à l'écoute après 0,95 s, mais la première réponse `/health` exploitable n'arrive qu'à 57,38 s côté client. Le budget conserve cette valeur haute observée ; elle ne décrit pas le temps de chargement intrinsèque du GGUF.

**Plafond initial : 8 100 s (2 h 15) par run hybride.** Le plus long passage à règles dure 34,76 s. Avec 62,91 s de démarrages et premières réponses, le coût fixe retenu est de 97,67 s. La projection par p95 donne 7 175,08 s d'inférence ; l'extrapolation de la vague la plus longue donne 1 507,99 s. La plus haute des deux projections est retenue, puis le total est arrondi au quart d'heure supérieur.

## Méthode et limites

- [Inférence brute](inference.json) : un chargement et un premier appel par modèle, puis quatre vagues de 12 appels 1B et 6 appels 4B. Au total, 74 appels locaux : 66 décisions d'action validées au format JSON, 8 mesures de charge forcées à 1 024 tokens d'entrée et 128 de sortie. Les cas de charge ne sont pas évalués pour la qualité de l'action. Les vagues incluent la préparation des requêtes ; les latences individuelles mesurent l'aller-retour de génération. Le p95 est le rang supérieur sur les appels à chaud, y compris les cas de charge. Les chargements sont relevés depuis le lancement du processus jusqu'à sa disponibilité, sans purge du cache disque. Mémoire crête : ensemble de travail Windows par processus, à ne pas additionner comme une mesure exacte de la mémoire totale.
- [Temps hors inférence](hors_inference.json) : trois passages du moteur historique à règles, 60 agents, 336 heures simulées, sans attente de rendu ni LLM. Ils mesurent un ordre de grandeur sur la même machine ; ce moteur utilise une cadence et des scénarios propres. Les passages ne comptent pas comme runs A de la nouvelle campagne. La mesure utilise le transport mémoire et SQLite ; elle ne couvre pas le coût d'intégration de Kafka, Godot, NetworkX, CodeCarbon ni du RAG complet.
- **Calcul** : temps fixe = plus long passage à règles + somme des temps de démarrage et de première réponse. Temps variable = maximum de `336 × p95_1B + 168 × p95_4B` et `28 × plus longue vague mesurée`. Le plafond initial par run hybride est la somme arrondie au quart d'heure supérieur. Il s'agit d'une limite de pilotage sur cette configuration CPU, pas d'une garantie de complétion ni d'une mesure d'un run hybride complet. Refaire une mesure intégrée avant la campagne, et réviser le plafond si le moteur, les modèles, les prompts, la cadence ou la machine changent.

## Rejouer les mesures

Depuis la racine du projet, avec Python 3.11+ sous Windows et le serveur llama.cpp ci-dessus. Préparer les deux GGUF dans un dossier de travail avec les noms `gemma3-1b.gguf` et `gemma3-4b.gguf`, vérifier leurs empreintes, et utiliser des chemins de sortie hors de `docs/mesures_m00` pour conserver les relevés d'origine. Les ports locaux 18891 et 18892 doivent être libres. Le script les ouvre sur l'adresse de boucle locale et arrête ses deux processus à la fin.

```text
python -B tests/benchmark_m00.py --runner <serveur.exe> --models <dossier-gguf> --logs <dossier-journaux> --output <nouveau-releve.json>
python -B tests/measure_rules_overhead.py <projet-historique> <nouveau-releve-hors-inference.json>
```

Le second script utilise les dépendances déjà disponibles dans le projet historique (`.test-deps`) et n'y écrit rien. La matrice expérimentale reste désactivée (`0` appel de campagne autorisé).
