# OneDrive Storage Reorganization Plan

Extracted from `onedrive-management` (archived 2026-06-04).

## Structure cible recommandée

```
/OneDrive/
├── Projets/
│   ├── CAO/               SolidWorks + Inventor + KICad + decoupe jet
│   ├── Code/              CODES
│   └── Projets/            Anciens projets
├── Scolaire/              Archives scolaires + Cours techniques
├── Admin/                 Documents (à trier) + Permis
├── Photos/                Backup papy + Pellicule + Voyages
├── Pro/                   Travail
├── Cuisine/               Recettes
├── Perso/                 Eva + Fake clothes + Upgrade imprimante
├── Archives/              Foxit + Games + Rush
├── À trier/              Revoir + fichiers à classer
```

## Gros consommateurs à adresser

| Dossier | Taille | Décision |
|---|---|---|
| backups appareils | 68 Go | Backups iPhone/iPad 2015-2023. À archiver hors OneDrive ou supprimer |
| Images/Backup HDD papy | 78 Go | Photos grand-père — À GARDER |
| Images/Pellicule | 8.4 Go | Pellicule iPhone — probablement déjà sur iCloud |
| Games | 12.5 Go | Jeux/installeurs — supprimer si plus utile |
| Documents | 8.8 Go | Fourre-tout 2015 — à trier dans Admin/ |
| Bureau | 20.8 Go | Sync desktop — à vérifier si nécessaire |

## Flux de travail pour réorganiser

1. Lister avec `composio execute "ONE_DRIVE_ONEDRIVE_FIND_FOLDER" -d '{"folder":"/"}'`
2. Analyser la structure (tailles, doublons, dossiers vides)
3. Créer nouveaux dossiers avec `COPY_ITEM` depuis un dossier vide template
4. Déplacer fichiers avec `COPY_ITEM` + `DELETE_ITEM` (combo fiable, attendre ~2s entre les deux)
5. Nettoyer dossiers vides avec `DELETE_ITEM`
