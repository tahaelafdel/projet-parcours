# FIÈVRE GRISE — Exigences et preuves attendues

**Source officielle lue :** `Mondes-Vivants_Projet-5A-IABD.html`, sections « Exigences détaillées », « Contraintes non négociables » et « Sujet 06 · FIÈVRE GRISE ». SHA-256 : `cdf3f4c35dd94fabc3baaf087fbb33298d56a8053eeaacec176eb334a1add1cde`.

Les exigences sont reformulées ci-dessous. Les jalons viennent de la section 5 de la roadmap. La colonne « Preuve attendue » décrit ce qui permettra de vérifier l'exigence ; elle n'atteste pas sa réalisation. Les niveaux sont ceux de la fiche, distincts des priorités P0/P1/P2 de la roadmap.

| ID | Niveau | Exigence | Jalon(s) | Preuve attendue |
|---|---|---|---|---|
| A1 | Socle | Une mémoire propre à chaque agent LLM influence ses décisions, y compris après plusieurs jours simulés. | M05, M06 | Décision reliée à un souvenir daté. |
| A2 | Socle | Les échanges en langage naturel modifient des croyances ou des actions. | M06, M09 | Dialogue et changement traçable chez le destinataire. |
| A3 | Standard | Deux profils peuvent décider différemment face au même stimulus ; l'écart est expliqué. | M06, M12 | Comparaison à stimulus identique. |
| A4 | Standard | Sorties de rôle, réponses inexploitables et absences de réponse sont tolérées, tracées et comptées. | M07, M10 | Tests de repli et compteurs d'incidents. |
| A5 | Standard | Au moins deux tailles de LLM, attribuées selon le rôle et l'expérience, sans attribution par catégorie sociale. | M06, M11 | Deux modèles utilisés, attribution documentée et benchmark. |
| A6 | Standard | Des agents à règles cohabitent avec les agents LLM ; la répartition est justifiée. | M02, M06 | Population hybride configurable. |
| B1 | Socle | Définir d'emblée le contexte commun en termes observables. | M00 | [Définition, équation et seuils préétablis](kpis.md). |
| B2 | Socle | Calculer un indicateur d'émergence pendant le run et l'afficher en phase avec la scène. | M04, M09 | Indicateur synchronisé avec la scène. |
| B3 | Socle | Distinguer un run avec émergence d'un run sans émergence. | M09, M12 | Deux runs contrastés ; M00 fournit des cas artificiels. |
| B4 | Excellence | Pour une variation marquée, remonter aux échanges précédents et argumenter leur rôle. | M09, M12 | Chronologie et discussion de la causalité. |
| C1 | Socle | Faire transiter les événements par Kafka et justifier leur granularité. | M03 | Flux, topics et justification des événements. |
| C2 | Socle | Configurer la population au lancement sans modification du code. | M01, M02 | Deux tailles sélectionnées par configuration. |
| C3 | Socle | Distinguer l'horloge simulée de l'heure de traitement, conservées par événement. | M03, M08 | Deux temps persistés et testés. |
| C4 | Socle | Sélectionner un mode synchrone ou asynchrone ; ce dernier prend en compte les latences réelles. | M08 | Deux modes exécutables et vérifiables. |
| C5 | Standard | Comparer phénomène et coût entre les deux modes, à scénario égal et avec hypothèse préalable. | M08, M12 | Contraste H5 du protocole, puis mesures. |
| C6 | Standard | Empêcher l'usage d'information indisponible au moment de l'action et comptabiliser les violations. | M05, M08 | Tests d'accès temporel et compteurs. |
| C7 | Excellence | Mesurer la latence événement→indicateur et son évolution sous charge. | M08, M13 | Distribution des délais par charge. |
| C8 | Excellence | Comparer deux tailles de population en soutenance. | M13 | Deux démonstrations paramétrées. |
| D1 | Socle | Montrer les agents et l'état du monde en direct dans Godot. | M04 | Carte, déplacements et état lisibles. |
| D2 | Socle | Inspecter mémoire et justification d'un agent LLM ; état et règle appliquée pour un agent à règles. | M04–M06 | Inspection pendant un run. |
| D3 | Socle | Injecter un événement dans l'interface et observer la propagation. | M04, M09 | Injection et chaîne d'effets observables. |
| E1 | Socle | Comparer au même monde à règles fixes et accepter un résultat nul si démontré. | M02, M12 | Même scénario, comparaison appariée. |
| E2 | Socle | Au moins cinq runs par configuration, au moins deux configurations et discussion de la dispersion. | M12 | Table des runs individuels et dispersion ; échelle justifiée. |
| E3 | Socle | Rejouer à l'identique visualisation et indicateurs sans appel LLM. | M10 | Rejeu hors inférence et vérification de l'identité. |
| E4 | Socle | Mesurer appels, tokens, temps de calcul et énergie si mesurable, puis les rapporter à l'apport. | M11, M12 | Fiches de coût par run et comparaison E1. |
| E5 | Standard | Évaluer la sobriété de l'hybride face à une population utilisant entièrement le plus grand modèle, à apport comparable. | M11–M13 | Contraste H6 à échelle égale. |
| F1 | Socle | Alimenter les décisions LLM par RAG et justifier les sources propres au sujet. | M05, M06 | Provenance des documents récupérés dans la décision. |
| F2 | Socle | Évaluer la pertinence du retrieval sur un échantillon de décisions. | M05 | Échantillon et jugements de pertinence. |
| F3 | Socle | Justifier les stockages du flux, de l'état courant, de l'historique et du corpus selon les usages. | M03, M05 | Décision d'architecture, volume, fréquence, latence et rétention. |
| F4 | Socle | Documenter et versionner les schémas ; isoler les événements non conformes sans arrêt du run. | M03 | Contrats et test de mise en quarantaine. |
| F5 | Standard | Interroger plusieurs runs par des requêtes reproductibles. | M12 | Requêtes et résultats réexécutables. |
| F6 | Standard | Remonter des KPI affichés jusqu'aux événements bruts. | M09, M10 | Audit des événements sources. |

**Contraintes transverses.** Monde fictif et neutre, Kafka, Godot, RAG, population paramétrable, modes sync/async et LLM gratuits. La fiche admet des API gratuites ; la roadmap retient deux modèles **génératifs locaux**. OpenJEV est un candidat distinct, NetworkX sert aux graphes et CodeCarbon à l'estimation instrumentée de l'énergie et du carbone. La fiche demande aussi de mettre les courbes en regard d'un SIR sans adaptation comportementale ; ce contrôle mécanique complète la baseline à règles dans le même monde. Aucun résultat n'est une prévision sanitaire.
