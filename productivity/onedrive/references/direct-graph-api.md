# Direct Graph API pour download, upload et mv

Quand `onedrive.py download` échoue (401 via `/content`, OU `UnicodeEncodeError` sur
accents AVANT même la requête) ou que `onedrive.py mv`/`upload` a des problèmes
d'encodage (espaces/accents/parenthèses), utilise l'API Graph directement.

⚠️ `onedrive.py download` a DEUX bugs distincts :
1. `UnicodeEncodeError: 'ascii' codec can't encode character '\xe9'` — plante sur
   tout chemin contenant un accent (é, è, …) AVANT d'atteindre le réseau.
2. `401 Unauthorized` sur l'endpoint `/content` même avec token valide.
La méthode `@microsoft.graph.downloadUrl` ci-dessous contourne les DEUX.

## Download via @microsoft.graph.downloadUrl

```python
import json, os, urllib.request as ur, urllib.parse as up

token = json.load(open(os.path.expanduser("~/.config/onedrive_token.json")))["access_token"]
remote = "Documents/Imports/Doccle/Fiscal_file.pdf"
local  = "/tmp/Fiscal_file.pdf"

# 1) Récupérer les métadonnées → downloadUrl pré-signé
clean = remote.lstrip("/")
encoded = up.quote(clean, safe="/")          # CLÉ : quote() gère accents/espaces/parenthèses
meta_url = f"https://graph.microsoft.com/v1.0/me/drive/root:/{encoded}"
req = ur.Request(meta_url, headers={"Authorization": f"Bearer {token}"})
with ur.urlopen(req) as resp:
    item = json.loads(resp.read())
dl_url = item["@microsoft.graph.downloadUrl"]  # URL pré-signée, sans auth

# 2) Télécharger via l'URL pré-signée
with ur.urlopen(ur.Request(dl_url)) as resp:
    data = resp.read()
with open(local, "wb") as f:
    f.write(data)
```

Astuce : si tu as déjà fait un `ls --json` du dossier, chaque item contient déjà
son `@microsoft.graph.downloadUrl` — pas besoin du GET métadonnées, télécharge direct.

## Upload / overwrite via PUT /content  (CONTREDIT le pitfall "upload fails on spaces")

Le vrai problème d'upload n'est PAS les espaces/parenthèses : c'est l'absence
d'URL-encoding. Avec `up.quote(path, safe="/")`, le PUT direct gère parfaitement
`2025-2026 LAMEL2- Transformateur triphasé (1).docx`. Ne JAMAIS renommer le
fichier avant upload — encode le chemin, c'est tout.

```python
def get_token():
    """Lit + refresh auto le token JSON (jamais pass, qui tronque les JWT)."""
    import time
    TOK = os.path.expanduser("~/.config/onedrive_token.json")
    j = json.load(open(TOK))
    if j.get("expires_at", 0) < time.time() + 120:
        data = up.urlencode({
            "grant_type": "refresh_token", "refresh_token": j["refresh_token"],
            "client_id": j["client_id"],
            "scope": "Files.ReadWrite.All offline_access openid profile",
        }).encode()
        resp = json.load(ur.urlopen(ur.Request(
            "https://login.microsoftonline.com/consumers/oauth2/v2.0/token", data=data)))
        j["access_token"] = resp["access_token"]
        j["refresh_token"] = resp.get("refresh_token", j["refresh_token"])
        j["expires_at"] = time.time() + resp["expires_in"]
        json.dump(j, open(TOK, "w"))
    return j["access_token"]

token = get_token()
remote = "/scolaire/2025-2026 LAMEL2- Transformateur triphasé (1).docx"
encoded = up.quote(remote, safe="/")
url = f"https://graph.microsoft.com/v1.0/me/drive/root:{encoded}:/content"
data = open("/tmp/local.docx", "rb").read()
req = ur.Request(url, data=data, method="PUT")
req.add_header("Authorization", f"Bearer {token}")
req.add_header("Content-Type",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document")
r = json.load(ur.urlopen(req))   # PUT sur chemin existant = OVERWRITE silencieux
print("OK", r["id"], r["size"])
```

Le PUT sur un chemin existant **écrase** le fichier (pas de doublon "Nom 1").
Vérifier ensuite via `ls --json` que `lastModifiedDateTime` correspond à l'instant.

## Move via PATCH /drive/items/{id}

```python
item = api_graph("GET", f"/me/drive/root:/{encoded}")
item_id = item["id"]
patch_data = {
    "parentReference": {"id": "<destination_folder_id>", "driveId": "YOUR_DRIVE_ID"},
    "name": "nouveau-nom.pdf"   # renomme ET déplace en 1 appel
}
result = api_graph("PATCH", f"/me/drive/items/{item_id}", patch_data)
```

### Obtenir l'ID d'un dossier par son chemin

```python
folder_path = "Documents/Imports/Traités"
encoded = up.quote(folder_path.lstrip("/"), safe="/")
folder_id = api_graph("GET", f"/me/drive/root:/{encoded}")["id"]
```

### Fonction utilitaire api_graph

```python
def api_graph(method, endpoint, data=None):
    url = f"https://graph.microsoft.com/v1.0{endpoint}"
    headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
    req = ur.Request(url, headers=headers, method=method,
                     data=json.dumps(data).encode() if data else None)
    with ur.urlopen(req) as resp:
        return json.loads(resp.read())
```

## Avantages par rapport à onedrive.py

| Opération | `onedrive.py` | Direct API |
|-----------|--------------|------------|
| Download | `/content` → 401 + UnicodeEncodeError sur accents | `@microsoft.graph.downloadUrl` + `quote()` → ✅ |
| Upload | OK mais casse sur espaces/parenthèses (pitfall #11) | PUT `/content` + `quote()` gère tout → ✅ |
| Move | Bug encoding espaces/accents | PATCH `parentReference` + `name` → ✅ |
| Move+Rename | 2 appels séparés | 1 seul PATCH |
