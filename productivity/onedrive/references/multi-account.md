# Multi-comptes OneDrive : perso + scolaire

## Token files

```bash
# Perso (iCloud)
~/.config/onedrive_token.json

# Scolaire (Hénallux)
~/.config/onedrive_token_school.json
```

## Device Code Flow pour compte scolaire/entreprise

Les comptes scolaires/entreprise utilisent le tenant `common` au lieu de `consumers` :

```bash
# Étape 1 : device code
curl -s -X POST "https://login.microsoftonline.com/common/oauth2/v2.0/devicecode" \
  -d "client_id=14d82eec-204b-4c2f-b7e8-296a70dab67e" \
  -d "scope=Files.ReadWrite.All offline_access openid profile"

# → user_code et device_code dans la réponse
# → L'utilisateur va sur https://login.microsoft.com/device, entre le user_code,
#   et se connecte avec son compte scolaire

# Étape 2 : échange du device_code
curl -s -X POST "https://login.microsoftonline.com/common/oauth2/v2.0/token" \
  -d "grant_type=urn:ietf:params:oauth:grant-type:device_code" \
  -d "client_id=14d82eec-204b-4c2f-b7e8-296a70dab67e" \
  -d "device_code=<DEVICE_CODE>"
```

## Stockage du token scolaire

Même format que le perso, dans un fichier séparé :

```python
# ~/.config/onedrive_token_school.json
{
    "access_token": "<token>",
    "refresh_token": "<refresh>",
    "client_id": "14d82eec-204b-4c2f-b7e8-296a70dab67e",
    "expires_at": time.time() + 3600
}
```

## Scopes

Les 4 scopes demandés sont le minimum pour du CRUD complet :
- `Files.ReadWrite.All` — lecture, écriture, suppression, déplacement
- `offline_access` — refresh token permanent
- `openid` — identité
- `profile` — profil

Pas de scope superflu — limite le risque de refus par l'admin IT.

## Différence avec le compte perso

| Aspect | Perso | Scolaire |
|--------|-------|----------|
| Tenant OAuth | `consumers` | `common` |
| Token file | `onedrive_token.json` | `onedrive_token_scolaire.json` |
| Compte Microsoft | user@example.com | student@university.be |
| Drive ID | `YOUR_DRIVE_ID` | À récupérer après auth |
| Approbation IT | Non requis | Requis (admin Hénallux) |
| App utilisée | Microsoft Graph Command Line Tools | Microsoft Graph Command Line Tools |

## Vérification après setup

```bash
# Lister la racine du OneDrive scolaire
python3 -c "
import json, urllib.request
with open('.config/onedrive_token_scolaire.json') as f:
    token = json.load(f)['access_token']
req = urllib.request.Request('https://graph.microsoft.com/v1.0/me/drive/root/children')
req.add_header('Authorization', f'Bearer {token}')
data = json.load(urllib.request.urlopen(req))
for item in data['value']:
    print(f'  {\"📁\" if \"folder\" in item else \"📄\"} {item[\"name\"]}')
"
```
