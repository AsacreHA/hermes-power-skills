# Device Code Flow — Token OneDrive Permanent

## Client ID qui fonctionne

`14d82eec-204b-4c2f-b7e8-296a70dab67e` — **Microsoft Graph Command Line Tools**
App publique officielle Microsoft. Accepte les comptes personnels (consumers).

## Client IDs qui NE fonctionnent PAS

- `04b07795-8ddb-461a-bbee-02f9e1bf7b46` (Azure CLI) → "first party application, the user does not have consent"
- `de8bc8b5-d9f9-48b1-a8ad-b748da725064` (Graph Explorer) → "invalid_client"

## Procédure

### Étape 1 : Obtenir un device code

```bash
curl -s -X POST "https://login.microsoftonline.com/consumers/oauth2/v2.0/devicecode" \
  -d "client_id=14d82eec-204b-4c2f-b7e8-296a70dab67e" \
  -d "scope=Files.ReadWrite.All%20offline_access%20openid%20profile"
```

Réponse : `user_code` (6-8 chars), `device_code` (long), `verification_uri`, `expires_in` (900s).

### Étape 2 : L'utilisateur entre le code

Dire EXACTEMENT :
> Va sur `https://www.microsoft.com/link`, entre le code `XXXXXX`, connecte-toi avec `user@example.com`, puis dis-moi "ok".

### Étape 3 : Échanger contre un token

```bash
curl -s -X POST "https://login.microsoftonline.com/consumers/oauth2/v2.0/token" \
  -d "grant_type=urn:ietf:params:oauth:grant-type:device_code" \
  -d "client_id=14d82eec-204b-4c2f-b7e8-296a70dab67e" \
  -d "device_code=<DEVICE_CODE>"
```

Réponse : `access_token` (JWT ~1500 chars), `refresh_token` (~400 chars), `expires_in` (3599s).

### Étape 4 : Stocker

🚨 **Ne pas utiliser `pass insert --multiline`** — tronque les tokens à ~13 chars.

```python
import json, time, os
token_obj = {
    "access_token": token["access_token"],
    "refresh_token": token["refresh_token"],
    "client_id": "14d82eec-204b-4c2f-b7e8-296a70dab67e",
    "expires_at": time.time() + 3599,
}
with open(os.path.expanduser("~/.config/onedrive_token.json"), "w") as f:
    json.dump(token_obj, f)
```

### Étape 5 : Vérifier

```bash
python3 ~/.hermes/skills/productivity/onedrive/scripts/onedrive.py ls /
```

## Rafraîchissement automatique

`onedrive.py` détecte l'expiration (via `expires_at`) et utilise le `refresh_token` automatiquement. Le nouveau token est sauvegardé dans `~/.config/onedrive_token.json` (via fichier temporaire `.tmp` + `os.rename` atomique).

## Scope

`Files.ReadWrite.All offline_access openid profile` — couvre toutes les opérations OneDrive (list, read, write, delete) + refresh token.
