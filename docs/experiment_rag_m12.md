# M12 · Plan d'ablation du retrieval

Plan fixé avant les nouveaux runs. Comparer deux politiques hybrides synchrones sur les cinq graines 4207, 7301, 16033, 26171 et 58757. Chaque run complet utilise 60 habitants, 336 heures simulées, les mêmes modèles et les mêmes 504 opportunités. Les deux bras utilisent la version actuelle du prompt et le plafond de 32 tokens de sortie.

Dans le bras avec retrieval, chaque agent LLM reçoit jusqu'à trois souvenirs sélectionnés par la recherche existante. Dans le bras sans retrieval, cette recherche est désactivée et la liste des souvenirs récupérés est vide. Dans les deux bras, le contexte contient les observations directes reçues pendant l'heure précédente ou à l'instant courant, limitées aux cinq plus récentes. Les croyances et intentions courantes de l'agent restent disponibles dans les deux cas. Le rappel à règles pour la population et les replis éventuels reste identique.

H4 prévoit moins de retournements de récit par résident-jour avec retrieval et une perte de couverture moyenne des récits complets strictement inférieure à 0,05. Les retournements comparent chaque récit complet au dernier récit complet observé du même habitant. La couverture est la moyenne des parts de récits complets aux clôtures J1–J14. La règle du protocole exige les deux conditions dans au moins quatre des cinq paires admissibles. Une paire est admissible si chaque taille de modèle a au moins 80 % de décisions appliquées dans chaque bras et si les journaux complets sont vérifiables. Les données manquantes et les échecs restent rapportés.

La graine et l'ordre des conditions sont identiques dans chaque paire. L'ordre des conditions alterne entre graines pour réduire un effet systématique de l'ordre d'exécution. Le plafond de 8 100 secondes par run reste en vigueur. Les sorties conservent les journaux scellés, les bases d'audit, les compteurs, les empreintes et les coûts temporels. Les valeurs énergétiques sont absentes si elles ne sont pas instrumentées.

Un pilote de 24 heures sur la première graine vérifie les deux branches avant la campagne. Le pilote n'entre pas dans les cinq paires.
