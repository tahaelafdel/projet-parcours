# M12 · Plan d'ablation de la taille de modèle (H6)

Plan fixé avant toute collecte. Le contraste de H6 oppose l'hybride `B` (6 habitants avec Gemma 4B, 12 avec Gemma 1B, 42 aux règles) à `B_tout_grand`, où les 60 habitants sont décidés par Gemma 4B. Même scénario, mêmes graines (4207, 7301, 16033, 26171, 58757), même prompt, même plafond de 32 tokens de sortie, même retrieval, mode synchrone. Le bras `B` réutilise les runs avec retrieval de la campagne RAG, exécutés avec le même code de run. `B_tout_grand` offre 1 680 opportunités par run au lieu de 504.

Critères de H6 tels que le protocole les fixe. `B_tout_grand` doit coûter moins de temps réel cumulé d'inférence et moins de tokens totaux que `B`, avec un écart absolu de consensus moyen J1–J7 et de cumul infecté sur N d'au plus 0,05. Comme `B_tout_grand` fait trois fois plus d'appels au grand modèle, le sens attendu est l'inverse de celui de H6 : l'hybride devrait coûter moins. Cette direction est notée avant les résultats, et H6 est évaluée telle que le protocole la formule.

Faisabilité. Un run complet tout-grand peut approcher le plafond de 8 100 s par run sur le CPU actuel. Avant d'engager cinq runs, un pilote de 24 heures sur la graine 4207 mesure le temps par appel dans les deux bras. Le pilote n'entre pas dans les paires. Si le temps extrapolé dépasse le plafond, la campagne complète n'est pas lancée et la décision est consignée ici, sans réduire l'échelle d'un seul bras.

Pilote exécuté (graine 4207, 24 h, retrieval actif). Le bras `B` a appliqué ses 36 décisions en 49 s. Le bras `B_tout_grand` a appliqué ses 120 décisions en 336 s, sans repli ni délai dépassé. Extrapolation linéaire à 14 jours : environ 690 s pour `B` (cohérent avec les 604 à 800 s mesurés) et environ 4 700 s pour `B_tout_grand`, sous le plafond de 8 100 s. La campagne complète est donc faisable : cinq runs `B_tout_grand`, soit environ 6,5 h de calcul CPU. Le bras `B` n'est pas relancé.


Statut. La campagne complète n'a pas été lancée, à la demande de l'auteur du projet. Seul le pilote de 24 heures existe.
