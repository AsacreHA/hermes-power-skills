# OneDrive Large File Upload (>4 MB)

## Contexte

L'API Microsoft Graph limite les uploads simples (PUT `/content`) à **4 Mo**. Pour les fichiers plus gros, il faut utiliser l'**upload session** (resumable upload).

## Recette complète (Python, zéro dépendance hors stdlib)

```python
import json, math, os
from urllib.request import Request, urlopen
from urllib.error import HTTPError
from urllib.parse import quote

# ===== CONFIG =====
TOKEN_FILE = "~/.config/onedrive_token.json"
LOCAL_FILE = "/tmp/mon_gros_fichier.exe"
REMOTE_PATH = "/Apps/mon_gros_fichier.exe"
# ==================

# 1. Charger le token
with open(os.path.expanduser(TOKEN_FILE)) as f:
    token_data = json.load(f)
access_token = token_data["access_token"]

file_size = os.path.getsize(LOCAL_FILE)
file_encoded = quote(os.path.basename(REMOTE_PATH), safe="")
path_encoded = quote(REMOTE_PATH.lstrip("/"), safe="/")

# 2. Créer une upload session
session_url = f"https://graph.microsoft.com/v1.0/me/drive/root:/{path_encoded}:/createUploadSession"
session_data = json.dumps({
    "item": {"@microsoft.graph.conflictBehavior": "rename"}
}).encode()

req = Request(session_url, data=session_data, headers={
    "Authorization": f"Bearer {access_token}",
    "Content-Type": "application/json"
}, method="POST")

session = json.loads(urlopen(req).read())
upload_url = session["uploadUrl"]
print(f"Upload session created for {file_size/1e6:.0f} MB")

# 3. Upload par chunks de 10 MiB
CHUNK = 10 * 1024 * 1024
with open(LOCAL_FILE, "rb") as f:
    for i in range(math.ceil(file_size / CHUNK)):
        start = i * CHUNK
        end = min(start + CHUNK, file_size) - 1
        data = f.read(end - start + 1)

        req = Request(upload_url, data=data, headers={
            "Content-Range": f"bytes {start}-{end}/{file_size}",
            "Content-Type": "application/octet-stream"
        }, method="PUT")

        resp = urlopen(req)
        if resp.status in (200, 201):
            result = json.loads(resp.read())
            print(f"✅ Upload complet: {result['name']} ({file_size:,} bytes)")
            break
        elif resp.status == 202:
            print(f"  Chunk {i+1} OK ({end-start+1} bytes)")
        else:
            print(f"❌ Erreur chunk {i+1}: {resp.status}")
            break
```

## Références

- [Microsoft Graph: Resumable Upload](https://learn.microsoft.com/en-us/graph/api/driveitem-createuploadsession)
- [onedrive.py script](/home/hermes/.hermes/skills/productivity/onedrive/scripts/onedrive.py) — `upload_large()` function

## Pièges

- **Content-Range header obligatoire** — Chaque chunk DOIT avoir `bytes {start}-{end}/{total}`. Sans ça → 400 Bad Request.
- **Dernier chunk** — Le serveur répond `201 Created` (pas `202 Accepted`) sur le dernier chunk. Traiter les deux.
- **Refresh token** — Si le token expire pendant l'upload (chunks longs), le premier chunk peut retourner 401. Le script `onedrive.py` gère le refresh automatiquement sur le premier chunk.
- **Taille max par chunk**: 60 MiB (limite OneDrive). Ici on utilise 10 MiB pour la fiabilité.
