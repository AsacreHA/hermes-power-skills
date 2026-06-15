# Token Setup — Microsoft Graph API

## Graph Explorer (temporaire, ~60 min)

1. https://developer.microsoft.com/graph/graph-explorer
2. Sign in avec le compte cible
3. Run `GET /me/drive/root/children` 
4. Onglet "Access token" → copier

Format pass :
```json
{"access_token":"eyJ...","refresh_token":"","client_id":"","client_secret":"","expires_at":""}
```

## Azure AD App (permanent, avec refresh_token)

### Créer l'app

1. https://portal.azure.com/#view/Microsoft_AAD_RegisteredApps/ApplicationsListBlade
2. Nouvelle inscription :
   - Nom : "Hermes OneDrive"
   - Comptes : "Microsoft personal" uniquement
   - Redirect URI : `http://localhost:53682/`
3. Noter **Application (client) ID**
4. Certificats & secrets → Nouveau secret client → noter la **valeur**
5. API autorisées → Ajouter → Microsoft Graph → Permissions déléguées :
   - `Files.ReadWrite.All`
   - `offline_access`

### Device Code Flow

```bash
# Obtenir le code
curl -X POST "https://login.microsoftonline.com/consumers/oauth2/v2.0/devicecode" \
  -d "client_id=CLIENT_ID&scope=Files.ReadWrite.All%20offline_access%20openid%20profile"

# Va sur https://microsoft.com/link, tape le code
# Puis échange :
curl -X POST "https://login.microsoftonline.com/consumers/oauth2/v2.0/token" \
  -d "client_id=CLIENT_ID" \
  -d "client_secret=CLIENT_SECRET" \
  -d "device_code=DEVICE_CODE_FROM_STEP1" \
  -d "grant_type=urn:ietf:params:oauth:grant-type:device_code"

# Stocker dans pass
pass insert --multiline onedrive/token
# Coller le JSON complet
```

Le JSON retourné contient `access_token`, `refresh_token`, et `expires_in`.

### Refresh automatique

Le script `scripts/onedrive.py` :
1. Vérifie `expires_at` dans le token 
2. Si expiré (ou si 401), utilise `refresh_token` pour en obtenir un nouveau
3. Sauvegarde le nouveau token dans pass
