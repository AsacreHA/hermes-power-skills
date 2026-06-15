# OneDrive Inventory — Session 2026-05-30

## Contexte

Premier scan complet du OneDrive personnel d'User
(user@example.com) via Composio ONE_DRIVE_ONEDRIVE_FIND_FOLDER.

## Arborescence racine

| Dossier | Taille | Éléments | Dernière modif | Notes |
|---|---|---|---|---|
| backups appareils | 68.0 Go | 4 ss-dossiers | 2021-12 | Backups iPhone/iPad |
| Images | 92.8 Go | 11 ss-dossiers | 2021-01 | Photos (papy, pellicule) |
| Bureau | 20.8 Go | 56 items | 2023-09 | Sync desktop |
| Documents | 8.8 Go | 145 items | 2015-12 | Fourre-tout partagé |
| Archives scolaires | 3.8 Go | 7 items | 2023-09 | Anciens cours |
| Pro | 1.7 Go | 2 items | 2022-05 | Travail |
| Permis | 746 Mo | 14 items | 2021-08 | Administratif |
| Foxit | 656 Mo | 1 item | 2022-02 | PDFs |
| upgrade imprimante | 386 Mo | 4 items | 2021-01 | Docs imprimante |
| Cours techniques | 240 Mo | 9 items | 2020-11 | Anciens cours |
| Inventor | 167 Mo | 81 items | 2020-12 | CAO |
| Photos voyage | 102 Mo | 148 items | 2023-04 | Photos |
| Projets | 99 Mo | 25 items | 2022-07 | Projets |
| Rush | 82 Mo | 60 items | 2020-09 | Divers |
| Projets SolidWorks | 79 Mo | 126 items | 2020-01 | CAO |
| KICad | 32 Mo | 1 item | 2025-07 | Électronique |
| Games | 12.5 Go | 1 item | 2021-03 | Jeux |
| autres | < 10 Mo | — | — | Eva, Recettes, Revoir, ... |
| **Vides** | **0 o** | **0** | — | raspberry, VM |
| **Doublon** | **4 Ko** | **2 items** | 2023-09 | Bureau - Copie |

## Contenu détaillé des gros dossiers

### backups appareils (68 Go)
- `iphone 11 pro max (apres police)` — 50.5 Go (2023-12)
- `iPad zantoine` — 11.2 Go, 431 fichiers (2021-12)
- `fichiers de sauvegarde a remettre dans documents` — 1.4 Go, 6 items (2023-09)
- `2015-03-115 iphone backup Antoine` — 350 Mo, 121 fichiers (2021-12)

### Images (92.8 Go)
- `Backup HDD externe photo papy` — 78 Go, 145 fichiers (dossier spécial `photos`)
- `Pellicule` — 8.4 Go, 64 fichiers (dossier spécial `cameraRoll`)
- `Backup Iphone` — 84 Mo
- `Captures d'écran` — 415 Ko
- Autres: AnyTrans (0), BlueStacks (0), Galerie Samsung (0), iPod Photo Cache (0), Screenshots (0), UbisoftConnect (0)

## Limites découvertes

- **Composio ne permet PAS move/rename/delete** sur OneDrive
- Le JSON output est souvent redirigé vers `storedInFile` — lire `outputFilePath` pour accéder aux données
- Les connexions EXPIRED ne se suppriment pas via le CLI (bug connu)
