# Composio OneDrive — Note de connexion

## État actuel (30 mai 2026)

Connexion OneDrive via Composio : **ACTIVE** (`one_drive_babe-captor`)

Le token est géré par le backend Composio. Aucune manipulation manuelle nécessaire.
Tant que `~/.composio/composio connections list` montre `one_drive` → `ACTIVE`, tout fonctionne.

## Pourquoi pas Azure AD App ?

Microsoft a bloqué la création d'inscriptions d'applications pour les comptes personnels seuls.
Le message d'erreur dit : *"La possibilité de créer des applications hors d'un répertoire a été déconseillée"*.

Solutions qui auraient fonctionné mais nécessitent un abonnement :
- M365 Developer Program (gratuit, 25 licences E5)
- Abonnement Visual Studio
- Azure payant

**Composio contourne ce problème** car il gère l'OAuth côté backend et expose les tokens via son proxy API.

## Limitation : pas d'outil "Créer dossier" natif

Composio n'a pas d'outil direct `CREATE_FOLDER` pour OneDrive.
**Workaround** : utiliser `ONE_DRIVE_COPY_ITEM` avec l'ID d'un dossier vide existant.

Dossier vide template disponible : **"Pièces jointes"** (0 items, à la racine du OneDrive).

```bash
# Trouver l'ID du dossier vide
~/.composio/composio execute ONE_DRIVE_ONEDRIVE_FIND_FOLDER -d '{"folder":"/","name":"Pièces jointes"}'

# Copier pour créer un nouveau dossier
~/.composio/composio execute ONE_DRIVE_COPY_ITEM -d '{
  "item_id": "<template_id>",
  "name": "NouveauDossier"
}'

# Pour créer dans un sous-dossier :
~/.composio/composio execute ONE_DRIVE_COPY_ITEM -d '{
  "item_id": "<template_id>",
  "name": "NouveauDossier",
  "parent_reference": {"id": "<parent_folder_id>", "driveId": "<drive_id>"}
}'
```

## Limitation : FIND_FOLDER ne liste QUE les dossiers

`ONE_DRIVE_ONEDRIVE_FIND_FOLDER` retourne uniquement les items de type dossier (propriété `folder`).
Les fichiers (PDF, images, etc.) ne sont pas inclus dans les résultats.

**Workaround pour lister fichiers + dossiers :** utiliser `ONE_DRIVE_GET_RECENT_ITEMS` avec `top: 200`,
qui retourne les fichiers et dossiers récemment modifiés/consultés, puis filtrer par nom de dossier parent.

Ou appeler directement l'API Graph via un token extrait du proxy Composio.

## Outils disponibles (backend)

Tous les slugs suivants sont résolus côté backend Composio, même s'ils ne sont pas dans le cache local
(`~/.composio/tool_definitions/`). La commande `composio tools list one_drive` met le cache à jour.

**Outils de fichier :**
- `ONE_DRIVE_DOWNLOAD_FILE` — Télécharger par item ID
- `ONE_DRIVE_DOWNLOAD_FILE_BY_PATH` — Télécharger par chemin (item_path sans / initial)
- `ONE_DRIVE_COPY_ITEM` — Copier/renommer un item
- `ONE_DRIVE_DELETE_ITEM` — Mettre à la corbeille
- `ONE_DRIVE_ONEDRIVE_CREATE_TEXT_FILE` — Créer fichier texte (dossier parent doit exister)

**Outils de liste :**
- `ONE_DRIVE_ONEDRIVE_FIND_FOLDER` — Liste les SOUS-DOSSIERS d'un dossier (pas les fichiers !)
- `ONE_DRIVE_GET_RECENT_ITEMS` — Fichiers et dossiers récents (max 200)
- `ONE_DRIVE_GET_ITEM` — Métadonnées d'un item par ID
- `ONE_DRIVE_GET_ROOT` — Dossier racine

**Outils de gestion :**
- `ONE_DRIVE_GET_DRIVE` — Infos et quota du drive
- `ONE_DRIVE_CREATE_LINK` — Créer un lien de partage
- `ONE_DRIVE_CREATE_ITEM_PERMISSION` — Gérer les permissions

## Cache des tool definitions

Le CLI Composio met en cache les slugs dans `~/.composio/tool_definitions/`. Parfois le cache est incomplet.
Les outils fonctionnent quand même via le backend, mais si un slug est refusé avec "Tool not found",
rafraîchir le cache :

```bash
~/.composio/composio tools list one_drive
```

## Vérification de l'état

```bash
# Test simple
~/.composio/composio execute ONE_DRIVE_GET_ROOT -d '{}'

# Voir l'espace disque (nécessite le drive ID)
~/.composio/composio execute ONE_DRIVE_GET_ROOT -d '{}' | grep driveId
~/.composio/composio execute ONE_DRIVE_GET_DRIVE -d '{"drive_id":"<ID>"}'
```
