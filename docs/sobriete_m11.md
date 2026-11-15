# M11 · Mesurer le coût d’un run Corvale

Depuis la racine du projet, exécuter les commandes ci-dessous. Utiliser un environnement dédié avec les versions de `requirements.lock` et la version de HTTPX de `requirements-observability.txt` à la place de celle du lock. Ce changement d’environnement résout la contrainte HTTPX de la dépendance Fief de CodeCarbon.

```text
python -B -m backend.observability rules episode scheduled --country MAR
python -B -m backend.observability.figure results
```

Démarrer les serveurs Gemma 1B et 4B sur les ports définis dans `configs/models/llamacpp_m06.yaml` avant les runs hybrides. Pour la comparaison, garder les mêmes serveurs actifs et préchargés aussi pendant le run à règles. `episode` attend un nouvel épisode de mémoire avant d’appeler un modèle. `scheduled` autorise un appel à une heure de décision sans attendre cet épisode. Les deux variantes hybrides gardent le plafond de trois appels, deux par personnage, les rôles Gemma et la recherche de mémoire à trois résultats.

La génération du PNG utilise Pillow. Les CSV et les traces sont disponibles indépendamment de cette dépendance.

`costs.csv` contient la durée murale, les appels, la couverture des compteurs de tokens, les décisions effectivement validées et les KPI. Le coût par point d’amélioration de l’exactitude finale est renseigné quand une baseline appariée existe et que le gain est strictement positif. Une décision validée désigne une décision acceptée par le moteur. Son utilité scientifique se juge sur les KPI. Les joules par décision répartissent l’énergie estimée de tout le run sur les décisions validées.

`carbon.csv` documente l’estimation en kWh et gCO₂eq, les composantes CPU/GPU/RAM, le pays et l’intensité effective. Sans `--country`, les champs d’énergie restent vides et le statut est `unmeasured`. Le pays `MAR` est l’hypothèse retenue à partir du fuseau Casablanca. Le mode hors ligne utilise une intensité nationale statique. Le mode machine inclut les autres processus de l’hôte, dont les serveurs d’inférence et leur consommation au repos. La RAM est estimée par CodeCarbon. Le relevé des GPU dépend de la prise en charge matérielle. Le disque, l’écran, le réseau et les périphériques ne sont pas isolés. La fenêtre s’ouvre avant le lancement du moteur et se ferme après le dernier pas, avant le contrôle de rejeu. Le chargement des modèles, Godot et le transport Kafka ne font pas partie du scénario mesuré. [Documentation CodeCarbon](https://docs.codecarbon.io/latest/reference/output/)

Sur ce poste, les logs indiquent un CPU modélisé à 42,5 W, la RAM estimée à 20 W et une RTX 5060 relevée par NVML alors que l’inférence tourne sur CPU. CodeCarbon utilise 630,014 gCO₂eq/kWh pour l’hypothèse Maroc. Ces mesures appariées à la graine 4207 portent sur 60 agents pendant 336 heures simulées. Une seule exécution par variante laisse le bruit de fond et les variations de durée non quantifiés.

Pour le pilote réduit, lancer seulement le serveur Gemma 4B et le laisser préchargé pendant les deux runs.

```text
python -B -m backend.observability rules_reduced all_large --country MAR --output results/m11-reduced
```

La paire réduite conserve la graine 4207 avec 12 agents sur 24 heures simulées. Le modèle reçoit une demande par agent à 8 h puis à 16 h. Les appels passent en série pour le serveur à un seul slot. Le moteur valide chaque proposition avant application et utilise ses règles de repli en cas d’échec. La variante couvre tous les agents et tous leurs créneaux dans ce pilote. Ses coûts se comparent au témoin réduit, car la première paire utilise une population et une durée différentes.

Le témoin réduit dure moins d’une seconde, en deçà du pas d’échantillonnage de CodeCarbon. Son énergie repose essentiellement sur la mesure de clôture et donne un ordre de grandeur.

| Variante sur 12 agents | Temps | Appels validés | Énergie estimée | Émissions estimées |
| --- | ---: | ---: | ---: | ---: |
| Règles | 0,38 s | 0 | 0,0085 Wh | 0,0053 gCO₂eq |
| Gemma 4B | 73,06 s | 24 sur 24 | 1,587 Wh | 1,000 gCO₂eq |

Gemma 4B totalise 4 284 tokens et une latence médiane de 2,97 s. Le pic reste à 2 agents infectieux et l’exactitude finale à 0 % sur cette journée. La part des décisions comptées comme précautions passe de 0 % à 100 %. Un seul essai sur 24 heures ne permet pas de conclure à un effet durable.

| Variante | Temps | Appels | Tokens | Émissions estimées | Pic I | Exactitude finale |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Règles | 9,01 s | 0 | 0 | 0,125 gCO₂eq | 19 | 50 % |
| Gemma sur épisode | 13,40 s | 3 | 538 | 0,185 gCO₂eq | 19 | 50 % |
| Gemma à horaire fixe | 15,53 s | 3 | 492 | 0,216 gCO₂eq | 19 | 50 % |

Les deux variantes Gemma ont atteint leur plafond d’appels. Le déclenchement sur épisode n’a donc pas réduit leur nombre dans ce pilote. L’exactitude finale étant identique, le coût par point d’amélioration est vide.
