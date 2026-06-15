# Microsoft Graph API via OAuth — Move/Delete OneDrive items

Composio ne permet PAS de déplacer ou supprimer des fichiers OneDrive.
Pour ces opérations, utiliser l'API Microsoft Graph directement.

## Obtenir un token (via navigateur)

1. Aller sur https://developer.microsoft.com/en-us/graph/graph-explorer
2. Se connecter avec le compte Microsoft
3. Copier le token (Access Token) depuis l'interface
4. L'utiliser dans les requêtes ci-dessous

## Déplacer un fichier/dossier

```bash
curl -X PATCH "https://graph.microsoft.com/v1.0/me/drive/items/{item-id}" \
  -H "Authorization: Bearer {token}" \
  -H "Content-Type: application/json" \
  -d '{
    "parentReference": {"id": "new-parent-folder-id"},
    "name": "optional-rename"
  }'
```

## Supprimer un fichier/dossier

```bash
curl -X DELETE "https://graph.microsoft.com/v1.0/me/drive/items/{item-id}" \
  -H "Authorization: Bearer {token}"
```

## Obtenir l'ID d'un dossier par son nom

```bash
curl -s "https://graph.microsoft.com/v1.0/me/drive/root/children" \
  -H "Authorization: Bearer {token}" | jq '.value[] | select(.name == "NomDossier") | .id'
```
