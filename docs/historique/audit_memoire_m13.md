# M13 · Audit de la mémoire et des prompts

## Périmètre vérifié

Le 15 novembre 2026, l'audit a suivi le chemin de la campagne hybride M12, depuis `decision_context` jusqu'au prompt de `StructuredBenchmark`. La sélection mémoire utilise l'identifiant du run, le propriétaire, la date de disponibilité et la date de réception. Les documents publics sont accessibles après leur date de publication. Les entrées de mémoire de travail ne sont accessibles qu'au pas courant. Le classement FTS5 et la similarité cosinus portent sur les lignes sélectionnées.

Un nouveau test construit le prompt réel avec une mémoire privée de l'agent, une mémoire privée d'un autre agent, une mémoire future et une mémoire portant le même propriétaire dans un autre run. Le prompt contient la première et exclut les trois autres ainsi que le bulletin public avant sa publication. Le contexte annonce une observation au pas courant. Les tests existants vérifient aussi la persistance d'un souvenir, les requêtes annotées et le rejet des observations futures.

```text
python -B -m unittest tests.test_temporal_retrieval tests.test_scheduler_m08
```

## Périmètre d'accès et limites

L'identité de l'agent est fournie par le moteur. Le contexte transmis comprend son profil, son lieu, son intention et les souvenirs sélectionnés. Lors de l'audit, le prompt incluait aussi l'état du marché et l'accessibilité du dispensaire calculés depuis l'état partagé. Ces deux champs ont été retirés des requêtes Gemma structurées et OpenJEV. Les listes d'actions des deux lanceurs hybrides sont désormais indépendantes de ces états. Le moteur continue de contrôler les préconditions réelles avant d'appliquer la proposition. Une action indisponible provoque un repli.

Le pilote de dialogue M06 transmettait la structure complète du personnage, y compris son état SEIR interne et ses attributs de maladie. Ces champs ont été retirés du prompt. L'intention à règles peut toujours refléter des symptômes marqués du personnage.

Un test exécute deux vagues hybrides de 18 agents avec les mêmes contextes et modifie uniquement l'état du marché et les horaires du dispensaire. Les prompts restent identiques. Un autre test inspecte la requête OpenJEV et un test inspecte le prompt du pilote de dialogue.

Le pilote Gemma 1B/4B corrigé a exécuté 36 propositions, toutes acceptées et appliquées, et ses 25 états ont passé le rejeu. Les cinq runs hybrides M12 publiés précédemment ont utilisé l'ancienne version des prompts. Leurs résultats et empreintes restent valables pour cette version et ne mesurent pas l'effet de la correction. Une nouvelle campagne serait nécessaire pour comparer les deux versions.

La passerelle écoute sur `127.0.0.1` dans son lanceur standard. Le flux de présentation expose à l'observateur les souvenirs affichés pour tous les habitants. L'isolation vérifiée concerne les contextes destinés aux agents et ne constitue pas un contrôle d'accès entre plusieurs utilisateurs de l'interface. Les journaux d'inférence contiennent les prompts complets et peuvent contenir des souvenirs simulés. Les archives d'audit et la base locale doivent être traitées comme les données qu'elles contiennent.

L'encodeur `corvale-concepts-v1` produit des vecteurs creux à partir des mots et d'un lexique local. Les vecteurs sont stockés en JSON. Ils peuvent révéler des termes du texte d'origine. Leur filtrage hérite de la sélection SQL. Les tests portent sur les cas construits et ne prouvent pas l'absence de toute fuite pour des données corrompues ou des changements futurs de code.
