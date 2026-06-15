# Inventaire des outils Composio OneDrive

Connexion active : `one_drive_babe-captor` (user@example.com)
Drive ID : `YOUR_DRIVE_ID`

## Outils disponibles et testés

| Slug | Fonction | Testé | Notes |
|------|----------|-------|-------|
| `ONE_DRIVE_GET_ROOT` | Infos racine du drive | ✅ | Retourne driveId, childCount, webUrl |
| `ONE_DRIVE_GET_DRIVE` | Détails drive + quota | ✅ | Via driveId |
| `ONE_DRIVE_GET_ITEM` | Métadonnées item par ID | ✅ | childCount, folder/file, taille |
| `ONE_DRIVE_ONEDRIVE_FIND_FOLDER` | Trouver dossier + lister enfants | ⚠️ | Liste les dossiers, PAS les fichiers. `expand:children` non supporté |
| `ONE_DRIVE_COPY_ITEM` | Copier item (async 202) | ✅ | `parent_reference` = `{"id":"...","driveId":"YOUR_DRIVE_ID"}` |
| `ONE_DRIVE_DELETE_ITEM` | Supprimer (corbeille) | ✅ | Par item_id |
| `ONE_DRIVE_DOWNLOAD_FILE_BY_PATH` | Télécharger par chemin | ⚠️ | Retourne JSON avec `content.s3url` → suivre l'URL |
| `ONE_DRIVE_GET_RECENT_ITEMS` | Fichiers récents | ⚠️ | Index incomplet |
| `ONE_DRIVE_CREATE_LINK` | Lien de partage | ✅ | |

## Outils manquants

- `ONE_DRIVE_ONEDRIVE_UPLOAD_FILE` — référencé mais pas dans le cache local
- `ONE_DRIVE_ONEDRIVE_CREATE_TEXT_FILE` — référencé mais pas dans le cache

## Outils inexistants

Pas de MOVE, RENAME, MKDIR natifs. Contournements :
- **Move** = COPY_ITEM (avec parent_reference) + DELETE_ITEM
- **Créer dossier** = COPY_ITEM d'un dossier vide template
- **Lister fichiers** = impossible via Composio seul

## Bugs critiques

1. FIND_FOLDER ne liste que les dossiers, jamais les fichiers
2. DOWNLOAD_FILE_BY_PATH retourne du JSON, pas des bytes
3. CREATE_TEXT_FILE : 404 si le dossier parent n'existe pas
4. `composio proxy` : feature non activée pour ce compte (payante)
