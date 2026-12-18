# Réponses aux questions du jury (Q1–Q6)

Chaque réponse s’appuie sur des mesures du dépôt ; les chiffres viennent de [résultats_conformite.md](resultats_conformite.md) sauf indication. Cinq graines par configuration, 60 habitants, 14 jours simulés.

## Q1 · Si l’on remplaçait les agents LLM par la baseline, qu’est-ce qui disparaîtrait ?

Disparaîtraient : les messages en langage naturel (0 contre 200 à 243 par run avec Phi-4 mini), les changements de croyance décidés par le modèle (0 contre 21 à 27) et la hausse de l’exactitude finale de la cause (0,50 sous règles, 0,57 à 0,63 avec modèle). Resteraient, avec peu de différence : le nombre d’infections (39, 59, 36, 50 et 58 sous règles ; 39, 60, 40, 54 et 57 avec Phi-4 mini autonome), le consensus J1–J7 (0,38 à 0,44, très proche) et l’émergence nulle dans la ville divisée. Conclusion : le modèle apporte du récit et de l’exactitude, pas de meilleurs résultats sanitaires.

## Q2 · L’indicateur mesure-t-il l’émergence ou la ressemblance des réponses d’un même modèle ?

L’indicateur E ne lit pas le texte des réponses : il compte, pour chaque habitant, un récit complet (cause, gravité, geste), exige une majorité d’au moins 70 % au plus tard à J7 et 60 % dans chaque quartier, et un habitant par quartier qui a acquis ce récit après une réception interpersonnelle tracée. Un bulletin diffusé à tous ne suffit pas ([kpis.md](kpis.md)). Preuve qu’il ne mesure pas la ressemblance : avec des agents à règles identiques, il vaut 1 dans 5 runs sur 5 de la ville confiante et 0 dans 5 runs sur 5 de la ville divisée. Limite : tous les modèles de cette étude sont petits ; nous ne l’avons pas testé avec un grand modèle qui répondrait de façon uniforme.

## Q3 · Quelle conclusion tiendrait avec dix fois plus d’agents, et laquelle tomberait ?

Mesuré jusqu’à 120 habitants ([charge](historique/charge_m13.md)) : le décalage entre un événement et son indicateur reste de l’ordre de 0,3 à 0,6 s côté Kafka, mais le consommateur devient limitant (1,2 s au 95ᵉ percentile à 120 habitants contre 42 ms à 40). Tiendrait probablement : la séparation confiance/ville divisée par l’indicateur (mécanisme de diffusion local). Tomberait : les coûts (un appel par habitant et par heure de décision ; 1 680 appels par run avec 60 habitants tous confiés au grand modèle), la durée en mode série, et tout ce qui dépend des 18 habitants confiés aux modèles. Nous n’avons pas mesuré à 600 habitants : c’est une extrapolation.

## Q4 · Avec un budget d’appels divisé par deux, que sacrifierait-on ?

On a déjà fait mieux que la moitié : l’hybride (6 habitants Gemma 3 4B, 12 Gemma 3 1B, 42 aux règles) utilise 70 % d’appels en moins que « tout grand », avec le même consensus (écart 0 sur les 5 graines). Ce qui tombe : la baisse d’infections obtenue en confiant les 60 habitants au grand modèle (écart d’infections supérieur à 3 dans 2 graines sur 5) et les précautions systématiques (0,57 contre 1,00). Le rédacteur de messages est le premier poste à supprimer : il ne change ni le consensus ni les infections sous règles, mais il apporte l’exactitude de la cause.

## Q5 · Une décision prise à partir d’une information mal retrouvée

Exemple mesuré ([mémoire](memoire_m05.md)) : sur nos requêtes annotées, la recherche « marché » ramène un souvenir d’archives sans rapport, et « eau » place l’ancienne épidémie avant la rumeur du puits ; la précision agrégée est de 5 sources pertinentes sur 8. Ce qu’a fait le système : l’habitant reçoit le souvenir parmi au plus trois, et le valide comme tout autre. Le système s’en aperçoit après coup seulement, par l’évaluation sur les requêtes annotées ; il ne détecte pas, au moment de la décision, qu’un souvenir est hors sujet. En revanche, la fuite d’informations (souvenir futur ou privé d’un autre habitant) est bloquée : zéro source interdite sur huit requêtes. Et l’ablation du retrieval ne montre aucun effet sur les récits (0 retournement dans les deux bras), donc aucun résultat du rapport ne dépend d’un souvenir mal retrouvé.

## Q6 · Le résultat principal tient-il en synchrone et en asynchrone ?

Oui pour les croyances : le consensus est identique dans les deux modes (bras à action seule). Non pour l’épidémie : l’asynchrone retarde les précautions de 5,6 à 7,0 heures simulées, réduit de 20 % le nombre de décisions du modèle et donne plus d’infections dans 3 graines sur 5 (+10, +8, +6 ; 0, 0 sur les deux autres), sans dépasser le seuil de quatre graines. Le mode synchrone décrit mieux le phénomène de croyance seul ; l’asynchrone décrit mieux le retard réel des précautions.
