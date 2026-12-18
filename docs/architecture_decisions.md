# Choix techniques : options, décision, mesures

Chaque choix ci-dessous donne les options envisagées, la décision retenue, les mesures qui l'appuient et sa limite. Les chiffres viennent des campagnes du dépôt (Corvale, 60 habitants, 14 jours, graines fixées avant la collecte), sauf mention contraire. Le détail des notes par jalon suit le tableau.

| # | Question | Options envisagées | Décision | Mesures qui l'appuient | Limite assumée |
|---|---|---|---|---|---|
| 1 | Où vit l'état du monde ? | Logique dans Godot ; moteur Python séparé | **Moteur Python seul source de vérité**, Godot affiche et envoie des commandes | Le rejeu de 337 états se fait sans moteur, par le même protocole snapshot + deltas ; les infections ne viennent que du moteur (SEIR, graine 4207) | Deux processus à lancer (le jeu lance la passerelle lui-même) |
| 2 | Comment publier les événements ? | Publication directe vers Kafka ; SQLite seul ; **outbox SQLite + Kafka** | **Même transaction SQLite** (état, événements, décisions, outbox), un publieur unique, Kafka en aval | Broker arrêté pendant le run : 5 310 événements livrés après redémarrage, 50 doublons écartés, 1 message invalide isolé ([M03](historique/verification_m03.json)). Partie en direct : 6 004 / 6 004 projetés après 12 s de coupure | Broker unique = point de défaillance ; au-delà de 120 habitants le consommateur limite (42 ms → 1,2 s) |
| 3 | Comment la mémoire choisit-elle les souvenirs ? | Tout mettre dans le prompt ; base vectorielle seule ; **filtre SQL puis classement** | **SQL filtre** (run, propriétaire, date de disponibilité) **avant** le classement FTS5 + concepts `corvale-concepts-v1` (+ BGE-M3 sur GPU en option), 3 souvenirs au plus | 8 requêtes annotées : précision 5/8, rappel 5/5, **0 source interdite ou future** ([mémoire](memoire_m05.md)) | Souvenir parfois hors sujet (« marché ») ; petit jeu d'évaluation interne |
| 4 | Quels modèles, servis comment ? | API en ligne ; Ollama sur processeur ; **llama.cpp sur GPU** | **Modèles gratuits locaux** (Gemma 3 1B/4B, Llama 3.2 3B, Phi-4 mini, Qwen3 4B) servis par llama.cpp, prompt ≤ 1 024 tokens, température 0, graine 4207, sortie JSON imposée | Run hybride de 14 jours : 850 s avec Ollama ([M12](experiment_hybrid_m12.md)), 138 s sur GPU (campagne E5) ; empreintes SHA-256 des poids dans `configs/models/gpu.yaml` | Une carte NVIDIA est nécessaire pour les modèles ; sinon les règles |
| 5 | Combien d'habitants confier aux modèles ? | Règles seules ; **hybride** (6 × 4B + 12 × 1B) ; tout grand (60 × 4B) | **Hybride** pour les campagnes, tout grand pour comparer | Hybride : 504 appels, 1,5 Wh ; tout grand : 1 680 appels, 8,2 Wh. Même consensus ; 70 % d'appels en moins ([valeur ajoutée](valeur_ajoutee.md)) | L'hybride ne reproduit pas la baisse d'infections du tout grand dans 2 à 3 graines sur 5 |
| 6 | Qui choisit l'action ? | Le modèle génératif seul ; OpenJEV seul ; **rédacteur + OpenJEV** | **Le modèle local rédige** (raison, croyance, message, lieu), **OpenJEV 2B choisit l'action** ; si l'un tombe, l'autre ou les règles décident | Bras J : 503 à 504 décisions sur 504 appliquées ; OpenJEV change l'action proposée dans ≈ 25 % des cas ; exactitude 0,57 à 0,63 contre 0,50 sous règles ([conformité](resultats_conformite.md)) | Le rédacteur double l'énergie d'OpenJEV seul (2,42 contre 1,22 Wh sur 24 h) |
| 7 | Que faire d'une proposition fausse ? | L'appliquer ; la corriger ; **la refuser et revenir aux règles** | **Validateur** : même habitant, même version du monde, aucune observation postérieure, action permise et réalisable ; croyance acceptée seulement si sa cause a été reçue ; sinon règles, incident compté (`/causality`) | OpenJEV seul : jusqu'à 32 propositions refusées sur 504 dans une graine, toutes remplacées par les règles sans arrêter le run ; 86 % des messages des habitants autonomes classés fidèles | Le détecteur de sortie de rôle ne voit que les formulations explicites |
| 8 | Le monde attend-il les modèles ? | **Synchrone** ; **asynchrone** | **Les deux**, synchrone par défaut ; en asynchrone chaque réponse porte `observed_through`, `effective_at` et son retard | Asynchrone : consensus identique, précautions prises 5,6 à 7 h simulées plus tard, 16 à 23 % de décisions de modèle en moins (389 à 424 contre 504), plus d'infections dans 3 graines sur 5, jamais moins ([temps](modele_temps.md)) | Effet variable selon la graine (0 à +14 infections) |
| 9 | Comment rejouer une partie ? | Relancer avec la même graine ; **journal des états** | **Journal JSONL scellé** `corvale-replay-v1` : snapshot, deltas avec SHA-256 de chaque état, chaîne de hash, sceau final | 337 états vérifiés ; un fichier modifié ou interrompu est refusé ; le rejeu ne fait aucun appel à un modèle (`python -B -m backend replay`) | La graine ne suffit pas : un modèle ne répond pas toujours pareil ni dans le même temps ; le journal pèse ≈ 9 Mo par partie |

## Notes de qualification par jalon

## État partagé et livraison des événements

La baseline utilise SQLite pour enregistrer état, événements et outbox dans une même transaction. Kafka découple publication et projection. Un renvoi après acquittement peut créer un doublon, qui est dédupliqué à la réception. Les événements invalides vont en quarantaine. La qualification M03 a livré 5 310 messages après arrêt du broker, dont 50 doublons injectés et une entrée invalide. Un broker unique reste un point de défaillance. [Détails et commandes](contrat_evenements.md) · [Mesures](historique/verification_m03.json).

L'alternative d'une publication directe depuis le moteur rendrait une coupure Kafka dépendante du succès de chaque envoi. L'outbox introduit du stockage local et impose un publieur unique par base.

## Rejeu de la présentation

La passerelle transmet des snapshots et deltas à Godot. Le journal scellé conserve les mêmes messages et un hash par état. La qualification compare 337 états et refuse les fichiers interrompus. Cette solution permet une démonstration depuis une archive locale. La reprise du moteur après interruption demande un travail complémentaire. [Rejeu et incidents](rejeu_m10.md).

Recalculer le monde à partir de la graine demanderait de reproduire les résultats et délais d'inférence. L'archive des trames et événements ajoute du volume, mais conserve les décisions effectivement observées.

## Modèles et décisions

Le moteur valide les actions structurées et garde les règles en repli. La campagne M12 attribue 12 agents à Gemma 1B et 6 à Gemma 4B. Les cinq runs hybrides synchrones ont validé 2 520 décisions. La comparaison appariée montre un consensus identique dans les dix runs, avec un nombre d'infections simulées variable selon la graine. [Résultats et protocole](experiment_hybrid_m12.md).

L'ordonnanceur asynchrone rejette une proposition lorsque sa version du monde n'est plus courante. Le pilote de cinq paires a observé dix propositions périmées sur dix. La traçabilité du lien entre une action LLM et le bulletin doit être complétée pour comparer le délai d'action sur les runs complets. [Pilote asynchrone](experiment_async_m12.md).

## Coût et temps observés

Le run hybride synchrone complet dure en moyenne 850,13 secondes sur cinq graines. La baseline à règles correspondante dure 9,12 secondes en moyenne. Le pilote CodeCarbon mesure l'ensemble de la machine avec CPU et RAM estimés. La durée de projection jusqu'à Godot mesurée en M08 est influencée par l'attente de lecture du lot. Sa médiane de 78,251 secondes ne représente pas une latence interactive intrinsèque. [Mesures de temps](modele_temps.md) · [Énergie et limites](sobriete_m11.md).

Un essai M13 avec Godot connecté avant publication mesure une médiane projection–réception comprise entre 60 et 80 ms pour trois tailles de population. Il ne mesure pas le rendu à l'écran ni le temps depuis la création des événements. Le premier essai M13, lancé sans attendre la connexion, a été conservé comme diagnostic et exclu de cette comparaison. [Méthode et résultats](historique/charge_m13.md).

Deux tailles ont été exécutées sur 336 pas. Le run Kafka M03 comporte 20 habitants et la campagne M12 60 habitants. Le rejeu hybride est disponible pour 60 habitants. Les mesures M08 concernent le run de 20 habitants. Ces deux relevés utilisent des parcours différents et ne constituent pas une comparaison de performance appariée.

Une mesure séparée de la baseline SQLite couvre 20, 60 et 120 habitants avec la même graine. Le temps passe de 2,44 à 29,32 secondes et le pic RSS échantillonné de 38,11 à 39,18 Mio. Les bases fermées occupent de 7,14 à 84,08 Mo. La mesure exclut Kafka et Godot. [Résultats de charge](historique/charge_m13.md).

## Travaux restant à qualifier

Les comparaisons de charge, la mémoire consommée, les ablations par taille et la comparaison asynchrone complète restent ouvertes. Les tests de coupure documentés couvrent le modèle indisponible, les doublons et les entrées invalides. Ils ne remplacent pas un essai de charge intégré avec Godot et Kafka.

Le plafond des réponses structurées a été ramené de 128 à 32 tokens après observation des sorties. Un pilote apparié a conservé les 36 actions. La cadence, les trois souvenirs et la granularité des contacts sont conservés en attendant les ablations. [Réglages et limites](historique/reglages_m13.md).

Le test d'intégration M13 confirme qu'un agent silencieux laisse un autre agent agir et que le compteur de timeout est visible dans l'API. Le pic Kafka a aussi été mesuré à 66 063 messages. [Rapport d'incidents](historique/incidents_m13.md).

L'audit du prompt confirme l'exclusion, dans le cas testé, des souvenirs privés d'un autre agent, futurs et issus d'un autre run. L'état du marché et l'accessibilité du dispensaire restent utilisés par le validateur, mais ont été retirés des prompts. Les anciennes mesures M12 correspondent à la version précédente. [Audit mémoire](historique/audit_memoire_m13.md).

## Installation en environnement vierge

Le 15 novembre 2026, un nouvel environnement virtuel Python 3.12 a été créé sur le même PC. Les 27 dépendances de `requirements.lock` ont été installées à partir des roues déjà présentes, avec l'accès à l'index désactivé. La commande `python -B -m backend smoke --config configs/runs/smoke.yaml` a renvoyé `status: ok`, puis les 29 tests ont réussi. Cette vérification concerne le socle Python. Les binaires Godot, Kafka, les modèles et CodeCarbon étaient déjà installés et n'ont pas été réinstallés dans cet environnement.

Une archive provisoire du code et des documents a ensuite été extraite dans un nouveau dossier. Les 33 tests y ont réussi avec cet environnement Python. Les bases, les modèles et les archives de résultats sont distribués séparément. Une installation complète sur un poste vierge reste à qualifier.
