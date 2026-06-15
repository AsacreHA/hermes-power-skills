# Cross-account OneDrive transfer (perso → school)

Pattern fiable pour transférer des fichiers entre deux comptes OneDrive.

## Script de référence

```python
#!/usr/bin/env python3
"""Upload datasheets from personal OneDrive to school OneDrive."""
import json, os, subprocess, shutil
from urllib.request import Request, urlopen

PERSO = os.path.expanduser("~/.hermes/skills/productivity/onedrive/scripts/onedrive.py")
SCOLAIRE = os.path.expanduser("~/.hermes/skills/productivity/onedrive/scripts/onedrive_school.py")
TARGET = "/path/on/school/drive"
TMP = "/tmp/ds_transfer"

# 1. List source via onedrive.py (handles encoding internally)
r = subprocess.run(["python3", PERSO, "ls", "--json", "/source/path"],
                  capture_output=True, text=True)
items = json.loads(r.stdout)

os.makedirs(TMP, exist_ok=True)
ok, err = 0, 0

for item in items:
    name = item["name"]
    dl = item.get("downloadUrl") or item.get("@microsoft.graph.downloadUrl")
    if not dl:
        continue
    
    tmpf = f"{TMP}/{name}"
    try:
        # 2. Download via downloadUrl (no auth needed)
        data = urlopen(Request(dl)).read()
        with open(tmpf, "wb") as f:
            f.write(data)
        
        # 3. Upload via onedrive_school.py
        r2 = subprocess.run(["python3", SCOLAIRE, "upload", tmpf, TARGET + "/"],
                          capture_output=True, text=True, timeout=60)
        os.remove(tmpf)
        
        if r2.returncode == 0:
            ok += 1
    except Exception as e:
        err += 1
        try: os.remove(tmpf)
        except: pass

shutil.rmtree(TMP, ignore_errors=True)
print(f"DONE: {ok} uploaded, {err} failed")
```

## Points clés

1. **Listing source** : utiliser `onedrive.py ls --json` (gère l'encodage accents/espaces)
2. **Download** : `@microsoft.graph.downloadUrl` ne nécessite PAS d'authentification
3. **Upload** : `onedrive_school.py upload` gère l'encodage et les large files (>4 Mo)
4. **Pas de swap de token** : les deux scripts ont leurs tokens respectifs en dur
5. **Toujours lister avant d'uploader** : ne pas construire de path avec des accents dans le code
