# Restrictions du tenant scolaire Hénallux

Tenant : Entra ID Education (`student@university.be`, drive type `business`).

## Restrictions connues

### 1. Rename PATCH → 403 Forbidden
```
PATCH /me/drive/items/{id}
{"name": "nouveau nom"}
→ 403 Forbidden
```
Le tenant bloque les renommages via API. Contournement : créer avec des noms temporaires ASCII, renommer dans l'UI OneDrive.

### 2. Path-based endpoints → 404 fréquents
```
GET /me/drive/root:/Cours/B2/Projet/Gestion administrative:/children
→ 404 (même si le dossier existe)
```
Préférer les endpoints ID-based :
```
GET /me/drive/items/{folder_id}/children
→ 200 OK
```

### 3. OData $filter → 400 avec accents/espaces
```
GET /me/drive/items/{id}/children?$filter=name eq 'électricité'
→ 400 Bad Request
```
Contournement : lister tous les enfants (`$top=200`) puis filtrer côté client.

### 4. Recycle Bin API → 400
```
GET /me/drive/recycleBin/items
→ 400 Bad Request
POST /me/drive/items/{id}/restore
→ 400 Bad Request
```
L'API corbeille n'est pas exposée sur ce tenant. Les suppressions sont irréversibles via API.

### 5. $search → parentReference null
```json
{"parentReference": {"path": null}}
```
Les résultats de search n'incluent pas le chemin parent. Utiliser l'ID d'item pour naviguer.

### 6. Dossiers fantômes après suppression
Après suppression d'un dossier, le nom reste réservé (corbeille inaccessible via API). Recréer → 409 Conflict → `conflictBehavior: rename` → `Nom 1`.

## Workflow fiable pour le scolaire

1. **Lister** → `items/{parent_id}/children?$top=200` (pas de `$filter`)
2. **Créer** → `POST items/{parent_id}/children` avec `{"name": "...", "folder": {}}`
3. **Upload** → `PUT items/{folder_id}:/{filename}:/content`
4. **Move** → `PATCH items/{id}` avec `{"parentReference": {"id": "..."}}`
5. **Éviter** → path-based endpoints (`root:/path`), OData filters, rename PATCH

## 🚨 Piège : Dossiers partagés depuis Teams

Les dossiers créés via Microsoft Teams (partages de groupe) apparaissent dans l'UI OneDrive mais sont **invisibles à l'API Graph** :
- `GET /children` ne les liste pas (0 items alors que l'UI en montre)
- `GET /root:/path` → 404
- `POST` pour créer un dossier de même nom → 409 Conflict (le nom est réservé)

**Conséquences :**
- Impossible de lister le contenu
- Impossible d'uploader dedans
- Impossible de créer des sous-dossiers au même niveau

**Seul contournement :** l'utilisateur doit manipuler ces dossiers via l'UI web OneDrive (glisser-déposer, renommer).

**Piège aggravant :** `conflictBehavior: replace` sur un dossier Teams → crée un **fichier de 0 octet** au lieu d'écraser le dossier. Si ça arrive : supprimer le fichier (via API, ça marche) puis recréer en dossier normal. Le dossier Teams original n'est pas affecté (il reste invisible à l'API).
