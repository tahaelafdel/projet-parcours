# Matrice de traçabilité A1–F6

État des preuves au 18 novembre 2026, d’après le sujet « Mondes Vivants ». « Vérifié » : démontré par des tests ou des runs complets. « Partiel » : démontré en pilote ou avec une limite écrite à côté.

| ID | Niveau | État | Preuve |
|---|---|---|---|
| A1 | Socle | Vérifié | Mémoire propre par habitant, datée et filtrée ; rappel d’un échange vieux de plusieurs jours qui change une décision (`tests/test_temporal_retrieval.py`) ; décisions et raisons mémorisées puis rappelées (`tests/test_autonomie.py`) ; souvenirs consultés visibles dans l’inspecteur. [Mémoire](memoire_m05.md) · [Autonomie](autonomie.md). Limite : l’ablation du retrieval ne montre aucun effet mesurable. |
| A2 | Socle | Vérifié | Messages rédigés en langage naturel, lus par le moteur et par les destinataires ; 2 à 6 changements de croyance par run après un message, dans 5 runs sur 5. [Résultats](resultats_conformite.md#a2--messages-en-langage-naturel-bras-l-contre-p-et-a) · `tests/test_langage.py`. Combinaison OpenJEV + rédacteur local mesurée sur 5 graines : [O/J](resultats_conformite.md#oj--openjev-pour-laction-modèle-local-pour-le-reste-avenant-du-18-novembre). |
| A3 | Standard | Vérifié | Profils différents face au même message : seuils de confiance et décisions différentes ; [pilote M06](historique/verification_m06.json) et inspecteur. |
| A4 | Standard | Vérifié | Réponses absentes, invalides, hors rôle ou périmées tracées et comptées ; repli à règles ; taux de sortie de rôle mesuré (0 sur environ 3 600 textes). [Incidents](historique/incidents_m13.md) · [Résultats](resultats_conformite.md). |
| A5 | Standard | Vérifié | Gemma 3 4B et 1B attribués selon le rôle et l’expérience du profil (allocation du scénario) ; cinq modèles de tailles différentes sur GPU. [Hybride](experiment_hybrid_m12.md) · [Modèles](modeles_gpu.md). Panel de 2 à 3 modèles à la fois avec OpenJEV en décideur final (scénario étendu, partie réelle Gemma 3 1B + Llama 3.2 3B). [Actions étendues](actions_etendues.md). |
| A6 | Standard | Vérifié | 42 agents à règles avec 18 agents LLM dans la même simulation ; répartition justifiée par profil et par budget. |
| B1 | Socle | Vérifié | [Définition et seuils](kpis.md) préenregistrés. |
| B2 | Socle | Vérifié | Consensus, exactitude, précautions et émergence calculés pendant le run et affichés dans Godot, relus depuis Kafka avec l’option Flux Kafka. |
| B3 | Socle | Vérifié | E = 1 dans 5 runs sur 5 de la ville confiante, E = 0 dans 5 runs sur 5 de la ville divisée. [Résultats](resultats_conformite.md). |
| B4 | Excellence | Vérifié | Plus forte variation (jour 4, consensus +0,20) remontée jusqu’aux 18 changements de croyance et aux messages qui les précèdent, avec leur texte. [Résultats](resultats_conformite.md#b4--les-échanges-qui-précèdent-un-basculement) · `experiments/echanges.py`. Limite : une seule chaîne passe par un message rédigé par le modèle. |
| C1 | Socle | Vérifié | Partie en direct publiée dans Kafka, indicateurs relus depuis la projection, reprise après coupure du broker. [Événements](contrat_evenements.md) · `VerifyJeu.gd -- kafka`. |
| C2 | Socle | Vérifié | Population choisie au lancement (20 à 120 dans le jeu, `--population`). |
| C3 | Socle | Vérifié | Temps simulé et temps de traitement sur chaque événement. [Événements](contrat_evenements.md). |
| C4 | Socle | Vérifié | Modes synchrone et asynchrone sélectionnables au lancement ; décisions tardives appliquées avec leur retard. [Temps](modele_temps.md). |
| C5 | Standard | Vérifié | Comparaison sur 5 graines avec hypothèse déclarée : retard de 5,6 à 7 h, décisions −20 %, infections plus élevées dans 3 graines sur 5, durée −11 %. Campagne de reproduction C5-bis (graines nouvelles) : retard confirmé, mais Pa − P ≥ +3 dans 3 graines sur 5 seulement et Pb (retard moitié) ne réduit pas l’effet. [Résultats](resultats_conformite.md). |
| C6 | Standard | Vérifié | Observation future refusée et comptée ; croyances limitées aux causes reçues. [Audit](historique/audit_memoire_m13.md) · `tests/test_autonomie.py`. |
| C7 | Excellence | Vérifié | Décalage événement → indicateur sous charge : 42 ms à 40 habitants, 1,2 s à 120 (consommateur limitant). [Charge](historique/charge_m13.md). |
| C8 | Excellence | Prêt | Deux tailles de population lançables depuis le jeu ; à montrer en soutenance. |
| D1 | Socle | Vérifié | Jeu pixel art en direct : santé, déplacements, messages, croyances. [Charte pixel](charte_pixel.md) · `VerifyPixel.gd`, `VerifyJeu.gd`. |
| D2 | Socle | Vérifié | Inspecteur : mémoire, messages reçus, souvenirs consultés, raison de la dernière décision, règle appliquée pour un agent à règles. Dossier de preuve par décision de modèle : texte rédigé, souvenirs, scores OpenJEV par action, verdict ; fiche de lieu au clic. [Actions étendues](actions_etendues.md). |
| D3 | Socle | Vérifié | Bulletin, rumeur et fermeture du marché injectés en direct. Scénario étendu : distribution de masques et campagne de dépistage en cartes. |
| E1 | Socle | Vérifié | Baseline à règles dans toutes les campagnes. [Rapport](rapport_technique.md). |
| E2 | Socle | Vérifié | 5 runs par configuration, au moins 2 configurations par contraste, dispersion publiée (consensus non nul avec la diffusion aléatoire). |
| E3 | Socle | Vérifié | Rejeu scellé sans modèle ; archive M10 reproduite à l’identique (337 trames). [Rejeu](rejeu_m10.md). |
| E4 | Socle | Vérifié | Appels, tokens et durée par run ; énergie estimée sur pilotes. [Sobriété](rapport_technique.md#partie-iii--bilan-de-sobriété) · [M11](sobriete_m11.md). Énergie du GPU mesurée sur des runs de 2 jours : hybride 0,31 Wh contre 1,53 Wh pour « tout grand » ([détail](resultats_conformite.md#e4--énergie-du-gpu-mesure-ajoutée-le-21-novembre)). Limite : une graine, GPU seul, runs de 14 jours non mesurés. |
| E5 | Standard | Partiel | Hybride contre tout grand sur 5 graines : −70 % d’appels, consensus identique ; écart d’infections supérieur à 3 dans 2 graines sur 5, donc apport non comparable sur l’épidémie. E5-bis (5 graines nouvelles) : H − G hors seuil dans 3 graines sur 5 ; H2 (18 habitants tous en 4B) égale G, prédiction « H ≈ H2 » réfutée. [Résultats](resultats_conformite.md). |
| F1 | Socle | Vérifié | Décisions LLM appuyées sur des souvenirs et documents retrouvés (12 sur 12 dans l’essai intégré). [Mémoire](memoire_m05.md). |
| F2 | Socle | Vérifié | Seize requêtes annotées, dont huit paraphrases fixées avant la mesure, aucune fuite. |
| F3 | Socle | Vérifié | [Architecture et stockage](rapport_technique.md#2-architecture-de-données). |
| F4 | Socle | Vérifié | Schémas v1 et v2 versionnés, quarantaine sans arrêt. [Événements](contrat_evenements.md). |
| F5 | Standard | Vérifié | Requêtes et scripts reproductibles (`experiments/`). |
| F6 | Standard | Vérifié | Lignée indicateur → événements bruts. [Graphes](historique/graphes_m09.md). |
