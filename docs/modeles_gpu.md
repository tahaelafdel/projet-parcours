# Modèles locaux sur GPU

Le 15 novembre 2026, les modèles génératifs ont été déplacés sur la carte graphique (RTX 5060, 8 Go) avec llama.cpp b12421 compilé pour CUDA 13.5. Les deux archives officielles (`llama-b12421-bin-win-cuda-13.5-x64.zip` et `cudart-llama-bin-win-cuda-13.5-x64.zip`) correspondent aux empreintes SHA-256 publiées par GitHub. Trois modèles déjà présents sur la machine ont été ajoutés à Gemma 3 1B et 4B : Llama 3.2 3B, Phi-4 mini et Qwen3 4B. Leurs fichiers GGUF ont été extraits des archives Ollama et vérifiés contre l’empreinte de chaque couche. La liste figée est dans `configs/models/gpu.yaml`.

Chaque modèle reçoit le gabarit de conversation qui lui est propre, appliqué par le serveur (`backend/agents/chat_model.py`), puis une génération contrainte par un schéma JSON limité aux actions réalisables à cet instant. Le moteur valide ensuite l’action, comme pour Gemma et OpenJEV.

## Comparaison sur les mêmes contextes

`python -B -m experiments.gpu_models --runner CHEMIN/llama-server.exe --models DOSSIER_GGUF` fait passer chaque modèle seul sur le GPU (la mémoire vidéo ne permet pas de tous les charger ensemble). Chaque modèle reçoit les trois décisions annotées de M07, puis la décision des 60 habitants d’une même simulation à 88 h, quatre heures après le bulletin, avec le contexte filtré par le temps et jusqu’à trois souvenirs. OpenJEV a été évalué sur les mêmes contextes.

| Modèle | Cas annotés (valides, accords) | Habitants à 88 h (valides) | Médiane par décision | Accord avec les règles | Actions choisies | Mémoire vidéo occupée |
|---|---|---|---|---|---|---|
| Gemma 3 1B | 3/3, 2/3 | 60/60 | 0,20 s | 19/60 | réduire 60 | 3087 Mio |
| Llama 3.2 3B | 3/3, 3/3 | 60/60 | 0,19 s | 19/60 | réduire 60 | 4495 Mio |
| Phi-4 mini | 3/3, 3/3 | 60/60 | 0,17 s | 23/60 | réduire 43, rester chez soi 17 | 5067 Mio |
| Qwen3 4B | 3/3, 2/3 | 60/60 | 0,31 s | 19/60 | réduire 56, rester chez soi 4 | 5334 Mio |
| Gemma 3 4B | 3/3, 2/3 | 60/60 | 0,34 s | 19/60 | réduire 60 | 5375 Mio |
| OpenJEV 2B | 3/3, 2/3 | 60/60 | 1,37 s | 23/60 | routine 4, réduire 43, rester chez soi 13 | non mesurée |

La mémoire vidéo indiquée est l’occupation totale de la carte pendant le test, affichage compris. L’accord avec les règles compare l’action du modèle à celle que la règle du scénario aurait prise pour le même habitant.

## Lecture

- Sur GPU, les modèles génératifs décident en 0,17 à 0,35 s, contre 1,3 à 2,7 s sur processeur pour Gemma lors des campagnes M12.
- Tous les décideurs produisent 60 décisions valides sur 60 une fois que seules les actions réalisables sont proposées. Avant cette correction, OpenJEV choisissait 17 fois « aller au dispensaire » à une heure où c’était impossible.
- Gemma 3 1B, Llama 3.2 3B et Gemma 3 4B choisissent presque toujours « réduire les contacts ». Phi-4 mini et OpenJEV varient davantage leurs choix. Une décision plus variée n’est pas pour autant plus juste : ces chiffres décrivent un seul instant d’une seule graine.
- Llama 3.2 3B et Phi-4 mini obtiennent 3 accords sur 3 cas annotés, les autres 2 sur 3. Trois cas ne suffisent pas à classer les modèles.

## Dans le jeu

Le menu **Nouvelle simulation** propose maintenant le décideur (règles, OpenJEV ou l’un des cinq modèles sur GPU) et la part des habitants qui lui est confiée (30 % ou tous). Le jeu lance lui-même le modèle sur le GPU, attend qu’il soit prêt puis démarre la passerelle avec `--llm MODELE` ou `--openjev`. Vérification de bout en bout avec 40 habitants dont 12 confiés au modèle : 12 décisions sur 12 appliquées dès la première vague pour Phi-4 mini, Qwen3 4B et OpenJEV.

Les chemins de llama.cpp et des modèles se règlent dans **Paramètres › Simulation**. Par défaut, le jeu les cherche dans `../../work/llamacpp-cuda` et `../../work/m00-models` depuis la racine du projet.


## Embeddings

BGE-M3 est aussi servi sur le GPU pour la recherche mémoire quand un modèle décide pour les habitants. Détails et évaluation : [mémoire](memoire_m05.md#embeddings-neuronaux-15-novembre-2026).
