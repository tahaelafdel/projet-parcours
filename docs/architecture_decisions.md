# Décisions d'architecture et mesures disponibles

## État partagé et livraison des événements

La baseline utilise SQLite pour enregistrer état, événements et outbox dans une même transaction. Kafka découple publication et projection. Un renvoi après acquittement peut créer un doublon, qui est dédupliqué à la réception. Les événements invalides vont en quarantaine. La qualification M03 a livré 5 310 messages après arrêt du broker, dont 50 doublons injectés et une entrée invalide. Un broker unique reste un point de défaillance. [Détails et commandes](events_m03.md) · [Mesures](verification_m03.json).

L'alternative d'une publication directe depuis le moteur rendrait une coupure Kafka dépendante du succès de chaque envoi. L'outbox introduit du stockage local et impose un publieur unique par base.

## Rejeu de la présentation

La passerelle transmet des snapshots et deltas à Godot. Le journal scellé conserve les mêmes messages et un hash par état. La qualification compare 337 états et refuse les fichiers interrompus. Cette solution permet une démonstration depuis une archive locale. La reprise du moteur après interruption demande un travail complémentaire. [Rejeu et incidents](rejeu_m10.md).

Recalculer le monde à partir de la graine demanderait de reproduire les résultats et délais d'inférence. L'archive des trames et événements ajoute du volume, mais conserve les décisions effectivement observées.

## Modèles et décisions

Le moteur valide les actions structurées et garde les règles en repli. La campagne M12 attribue 12 agents à Gemma 1B et 6 à Gemma 4B. Les cinq runs hybrides synchrones ont validé 2 520 décisions. La comparaison appariée montre un consensus identique dans les dix runs, avec un nombre d'infections simulées variable selon la graine. [Résultats et protocole](experiment_hybrid_m12.md).

L'ordonnanceur asynchrone rejette une proposition lorsque sa version du monde n'est plus courante. Le pilote de cinq paires a observé dix propositions périmées sur dix. La traçabilité du lien entre une action LLM et le bulletin doit être complétée pour comparer le délai d'action sur les runs complets. [Pilote asynchrone](experiment_async_m12.md).

## Coût et temps observés

Le run hybride synchrone complet dure en moyenne 850,13 secondes sur cinq graines. La baseline à règles correspondante dure 9,12 secondes en moyenne. Le pilote CodeCarbon mesure l'ensemble de la machine avec CPU et RAM estimés. La durée de projection jusqu'à Godot mesurée en M08 est influencée par l'attente de lecture du lot. Sa médiane de 78,251 secondes ne représente pas une latence interactive intrinsèque. [Mesures de temps](temps_m08.md) · [Énergie et limites](sobriete_m11.md).

Un essai M13 avec Godot connecté avant publication mesure une médiane projection–réception comprise entre 60 et 80 ms pour trois tailles de population. Il ne mesure pas le rendu à l'écran ni le temps depuis la création des événements. Le premier essai M13, lancé sans attendre la connexion, a été conservé comme diagnostic et exclu de cette comparaison. [Méthode et résultats](charge_m13.md).

Deux tailles ont été exécutées sur 336 pas. Le run Kafka M03 comporte 20 habitants et la campagne M12 60 habitants. Le rejeu hybride est disponible pour 60 habitants. Les mesures M08 concernent le run de 20 habitants. Ces deux relevés utilisent des parcours différents et ne constituent pas une comparaison de performance appariée.

Une mesure séparée de la baseline SQLite couvre 20, 60 et 120 habitants avec la même graine. Le temps passe de 2,44 à 29,32 secondes et le pic RSS échantillonné de 38,11 à 39,18 Mio. Les bases fermées occupent de 7,14 à 84,08 Mo. La mesure exclut Kafka et Godot. [Résultats de charge](charge_m13.md).

## Travaux restant à qualifier

Les comparaisons de charge, la mémoire consommée, les ablations par taille et la comparaison asynchrone complète restent ouvertes. Les tests de coupure documentés couvrent le modèle indisponible, les doublons et les entrées invalides. Ils ne remplacent pas un essai de charge intégré avec Godot et Kafka.

Le plafond des réponses structurées a été ramené de 128 à 32 tokens après observation des sorties. Un pilote apparié a conservé les 36 actions. La cadence, les trois souvenirs et la granularité des contacts sont conservés en attendant les ablations. [Réglages et limites](reglages_m13.md).

Le test d'intégration M13 confirme qu'un agent silencieux laisse un autre agent agir et que le compteur de timeout est visible dans l'API. Le pic Kafka a aussi été mesuré à 66 063 messages. [Rapport d'incidents](incidents_m13.md).

L'audit du prompt confirme l'exclusion, dans le cas testé, des souvenirs privés d'un autre agent, futurs et issus d'un autre run. L'état du marché et l'accessibilité du dispensaire restent utilisés par le validateur, mais ont été retirés des prompts. Les anciennes mesures M12 correspondent à la version précédente. [Audit mémoire](audit_memoire_m13.md).

## Installation en environnement vierge

Le 15 novembre 2026, un nouvel environnement virtuel Python 3.12 a été créé sur le même PC. Les 27 dépendances de `requirements.lock` ont été installées à partir des roues déjà présentes, avec l'accès à l'index désactivé. La commande `python -B -m backend smoke --config configs/runs/smoke.yaml` a renvoyé `status: ok`, puis les 29 tests ont réussi. Cette vérification concerne le socle Python. Les binaires Godot, Kafka, les modèles et CodeCarbon étaient déjà installés et n'ont pas été réinstallés dans cet environnement.

Une archive provisoire du code et des documents a ensuite été extraite dans un nouveau dossier. Les 33 tests y ont réussi avec cet environnement Python. Les bases, les modèles et les archives de résultats sont distribués séparément. Une installation complète sur un poste vierge reste à qualifier.
