# Images du scénario « Corvale étendu »

Générées le 2026-11-27 avec Pixellab. **Total dépensé : 104 générations** (solde 1 857 → 1 753).

## Habitants masqués (état `Masque`, 64 px, low top-down, 8 rotations + marche 4 directions × 6 images)

Arborescence : `personnages/<profil>/Masque/rotations/<dir>.png` et
`personnages/<profil>/Masque/animations/marche/<dir>/frame_000..005.png` (comme `Idle`).
Chaque dossier `Masque/` contient aussi un `metadata.json` propre à l'état ; le `metadata.json`
du profil et les dossiers `Idle/` n'ont pas été modifiés.

| Profil | id de l'état Masque | Générations |
|---|---|---|
| soignante | 93feebb3-0d7d-4e68-a2d9-d5e42dc80cd2 | 10 + 4 |
| commercant | 99a3b276-0421-499d-85cd-36c62bee7f2e | 10 + 4 |
| parent | 947193a0-13fc-40fb-a06c-c7f446ffba7f | 10 + 4 |
| sceptique | 345238ee-bc3f-4ace-a682-d4b10a8b59e7 | 10 + 4 |
| vulnerable | 8a57818c-385e-4579-be1f-40330b4776bc | 10 + 4 |
| ouvrier | ed5fca8f-4230-481c-ab51-9492341bc7ad | 10 + 4 |
| voisin | 77ae5c80-7eab-4a94-aaff-193d4f5356c0 | 10 + 4 |

## Bâtiments (160×128, vue de face) et cartes (96×96)

| Fichier | id Pixellab (map object) | Générations |
|---|---|---|
| objets/pharmacie.png | 9448feb1-098f-4a32-a9a2-3aa2eee1e834 | 1 |
| objets/centre_depistage.png | b0ebd95f-430d-4933-99b0-0cd6637557a0 | 1 (+1 essai rejeté : c5e529d2-…, vue 3/4 avec herbe) |
| objets/carte_masques.png | e375e4b0-b2f1-4e55-9a6b-77e94f71bfd2 | 1 |
| objets/carte_depistage.png | 5e497eb1-b3c2-4a10-a421-cae8310c6708 | 1 (+1 essai rejeté : 1c51f7d6-…, personnages minuscules) |

Pharmacie et centre de dépistage gardent un mince liseré d'herbe en bas, comme `dispensaire.png`.

## Icônes d'action (24×24, fond transparent, palette Corvale stricte) — 0 génération

Dessinées pixel par pixel (grilles écrites à la main, rendues en PNG par un petit script),
sans id Pixellab : `icones/maintenir.png` (sablier), `reduire.png` (personne + flèche vers le bas),
`isoler.png` (maison), `rentrer.png` (flèche vers une maison), `distance.png` (deux personnes écartées),
`dispensaire.png` (croix rouge), `tester.png` (tube de test), `masque.png` (masque blanc),
`aider.png` (cœur), `courses.png` (panier), `ouvrir.png` (boutique + pastille verte),
`fermer.png` (boutique au rideau baissé + pastille rouge).
