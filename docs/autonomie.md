# Autonomie des habitants confiés à un modèle

Ajout du 15 novembre 2026. Les habitants confiés à un modèle génératif (Gemma 3, Llama 3.2, Phi-4 mini, Qwen3) ne choisissent plus seulement une action parmi quatre. À chaque heure de décision, ils renvoient aussi une raison, la cause qu’ils croient vraie, une personne à prévenir et un lieu où aller. Le moteur valide chaque élément avant de l’appliquer. Les habitants aux règles ne changent pas, et l’archive M10 est reproduite à l’identique (337 trames, 0 écart).

## Ce que le modèle reçoit et peut choisir

Le contexte contient le profil, le lieu, l’intention, les faits accessibles, jusqu’à trois souvenirs retrouvés par la recherche mémoire et, désormais, la dernière décision de l’habitant avec sa raison. Il propose les valeurs permises de chaque choix :

| Choix | Valeurs proposées | Règle du moteur |
|---|---|---|
| Croyance sur la cause | la croyance actuelle et les causes portées par un message **déjà reçu** | Une cause jamais reçue est refusée et signalée. Le changement est enregistré comme un événement de croyance relié au message source. |
| Personne à prévenir | les proches du réseau social et les personnes présentes au même endroit (8 au plus), ou personne | L’alerte transmet la croyance actuelle. Elle n’est acceptée que si cette croyance porte une cause (contact rapproché ou puits). Le destinataire la reçoit comme un message et l’adopte selon les mêmes seuils de confiance que les autres messages. |
| Lieu | les lieux publics ouverts à cette heure (marché exclu s’il est fermé), ou nulle part | Le lieu guide les déplacements jusqu’à la décision suivante. Il est refusé si l’habitant reste chez lui ou va au dispensaire. |
| Raison | une phrase de 160 caractères au plus | Affichée dans l’inspecteur et mémorisée. |

La décision et sa raison sont enregistrées dans la mémoire épisodique de l’habitant (« Ma décision de 8 h », source : moi). Elles reviennent dans le contexte de la décision suivante.

OpenJEV reste limité au choix de l’action. Il note chaque option par une question séparée, et quatre questions prennent environ 9 à 10 s par habitant, avec ou sans cache de préfixe, contre moins d’une demi-seconde pour les modèles génératifs sur GPU. Sa décision est quand même mémorisée et revient dans son contexte.

## Vérification

- `tests/test_autonomie.py` : croyance jamais reçue refusée, cause reçue adoptée puis transmise à un proche (le message apparaît dans sa mémoire), lieu choisi suivi par les déplacements, sortie refusée pour un habitant qui reste chez lui, décision mémorisée et rappelée, aucune cause reçue plus tard proposée plus tôt.
- Essai réel avec Phi-4 mini, 10 habitants, deux vagues de décisions après le bulletin : 20 décisions sur 20 acceptées. Six habitants ont adopté la cause du bulletin, neuf alertes ont été transmises (cinq puis quatre), deux lieux ont été choisis.
- Jeu (`VerifyJeu.gd`) : Phi-4 mini et OpenJEV, 12 décisions sur 12 appliquées à la première vague ; rejeu et partie à règles inchangés. [Capture](historique/jeu3d_autonomie.png).

## Limites observées

- Les raisons de Phi-4 mini sont très répétitives (« Prévenir la propagation de l’épidémie ») et sont souvent recopiées d’une décision à l’autre, puisque la décision précédente est dans le contexte.
- Le modèle peut faire adopter à un habitant une cause qu’il a reçue même si les règles l’en auraient empêché. Le sceptique du quartier bas a ainsi adopté la thèse du dispensaire : le moteur vérifie que l’information a été reçue, pas que le profil la rendrait crédible.
- Les choix restent bornés : quatre actions, un lieu parmi six, une personne parmi huit. Les habitants n’ont ni plan sur plusieurs jours ni conversation libre.
- Effet mesuré sur cinq graines ([campagne](experiment_autonomie.md)) : consensus J1–J7 +0,038 et exactitude finale +0,17 par rapport au même modèle sans autonomie, sous le seuil fixé à l’avance pour le consensus ; aucun effet sur les infections.


## Messages en langage naturel (16 novembre 2026)

Quand un habitant confié à un modèle génératif prévient quelqu’un, il écrit lui-même la phrase qu’il lui dit. Le moteur ne transmet pas l’intention de l’auteur : il lit le texte (`backend/agents/language.py`) et en tire la cause portée, par mots-clés. Un message vague ne transmet aucune cause, et un message qui dit autre chose que ce que croit son auteur transmet ce qu’il dit. Chaque message est donc classé fidèle, déformé ou vague.

- Destinataire à règles : il reçoit le texte en mémoire et applique ses seuils de confiance à la cause lue.
- Destinataire confié à un modèle : aucune adoption automatique. Le texte apparaît dans son contexte (« Message de … à 8 h : « … » »), la cause lue devient une croyance qu’il a le droit d’adopter, et c’est lui qui décide.
- Les habitants à règles relaient par phrases types (scénarios avec bouche-à-oreille).

Les raisons et les messages passent par un détecteur de sortie de rôle (mention d’IA, de simulation, refus ou posture d’assistant). Un message hors rôle n’est pas transmis. Les incidents sont comptés (`role_checked`, `role_exits`) et affichés dans l’inspecteur. Le détecteur repose sur des formulations explicites : il ne voit pas une sortie de rôle exprimée autrement. Tests : `tests/test_langage.py`.


## OpenJEV pour l’action, modèle local pour le reste (18 novembre 2026)

Répartition des rôles retenue : **OpenJEV 2B décide de l’action** de l’habitant, et **un modèle génératif local rédige tout le reste** — raison, cause crue, personne prévenue avec son message, lieu choisi. Pour chaque habitant, le modèle local lit d’abord le contexte et écrit ces éléments ; OpenJEV reçoit ensuite le même contexte, enrichi de ce raisonnement (« Mon raisonnement : … », « Cause que je crois vraie : … »), et choisit seul l’action parmi celles qui sont permises. L’action proposée par le modèle local est conservée dans la trace mais n’est pas appliquée. Si le modèle local échoue, OpenJEV décide quand même ; si OpenJEV échoue, les règles décident. Le moteur valide l’action, la croyance, le message et le lieu comme pour les autres décideurs.

Dans le jeu : **Nouvelle simulation › OpenJEV 2B (GPU) › Rédaction par** (Gemma 3 1B par défaut, qui tient sur la carte à côté d’OpenJEV et de BGE-M3 ; les modèles plus grands y tiennent en déportant une partie de leurs couches sur le processeur). Passerelle : `--openjev open-jev --llm gemma3-1b`. Code : `backend/agents/combined.py`. Tests : `tests/test_combine.py`. Vérification de bout en bout (`VerifyJeu.gd -- duo`, 40 habitants, 12 confiés) : 12 actions sur 12 choisies par OpenJEV et 12 raisons rédigées par Gemma 3 1B à la première vague. Coût : environ 2 s par habitant (rédaction, puis décision). Campagne sur cinq graines (bras O et J) : [résultats](resultats_conformite.md#oj--openjev-pour-laction-modèle-local-pour-le-reste-avenant-du-18-novembre). Le rédacteur change aussi les croyances : consensus J1–J7 −0,10 par rapport à OpenJEV seul, infections +12 en médiane, exactitude +0,12.
