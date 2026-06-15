---
name: onedrive
description: "Fichiers OneDrive → ls/mv/rm/mkdir/upload/download/info/quota (token Device Code Flow permanent, refresh auto)"
version: 1.2.0
author: User
license: MIT
metadata:
  hermes:
    tags: [onedrive, microsoft, graph, cloud, storage, composio]
    related_skills: [icloud-email, scans-auto, traites-classifier, teams-sharepoint-drive]
prerequisites:
  commands: []
  config_files:
    - ~/.config/onedrive_token.json
    - ~/.config/onedrive_token_school.json
---

# OneDrive via Microsoft Graph API

## Contexte

| Compte | Email | Drive ID | Token | Statut |
|--------|-------|----------|-------|--------|
| **Perso** | `user@example.com` | `YOUR_DRIVE_ID` | `~/.config/onedrive_token.json` | ✅ Actif | `onedrive.py` (tenant `consumers`) |
| **Scolaire (Hénallux)** | `student@university.be` | via Teams site | `~/.config/onedrive_token_school.json` | ✅ Actif (admin consent 12/06/2026) | `onedrive_school.py` (tenant `common`) |

**Deux approches fonctionnelles :**

| Approche | Statut | Token | Opérations |
|----------|--------|-------|------------|
| **Device Code Flow + onedrive.py** (primaire) | ✅ Permanent | `~/.config/onedrive_token.json` (refresh auto) | Tout : ls, mkdir, mv, rm, upload, download, info, quota |
| **Composio CLI** (secondaire, perso uniquement) | ✅ Actif | Géré par Composio | Limité : list folders, copy, delete, download via S3. ⛔ Ne pas utiliser pour le school (connexions EXPIRED impossibles à reconnecter en headless). |

## Multi-comptes : perso + school

Pour gérer deux comptes OneDrive simultanément (perso iCloud + school Hénallux), utiliser **deux scripts séparés** :

| Script | Compte | Token | Usage |
|--------|--------|-------|-------|
| `onedrive.py` | Perso (iCloud) | `~/.config/onedrive_token.json` | `python3 ~/.hermes/skills/productivity/onedrive/scripts/onedrive.py ls /` |
| `onedrive_school.py` | Scolaire (Hénallux) | `~/.config/onedrive_token_school.json` | `python3 ~/.hermes/skills/productivity/onedrive/scripts/onedrive_school.py ls /` |

`onedrive_school.py` est une copie de `onedrive.py` avec seulement la ligne `TOKEN_FILE` changée (pointe vers le token school). Mêmes commandes, même comportement. **Plus besoin de swapper les tokens.**

## Approche primaire : Device Code Flow + onedrive.py

**Client ID qui fonctionne** : `14d82eec-204b-4c2f-b7e8-296a70dab67e` (Microsoft Graph Command Line Tools — app publique officielle, accepte les comptes personnels).

⚠️ **Le client_id d'Azure CLI (`04b07795-...`)** ne fonctionne PAS avec les comptes personnels (erreur "first party application, the user does not have consent").

### Obtenir un token permanent (à faire une fois)

```bash
# Étape 1 : Obtenir un code device
curl -s -X POST "https://login.microsoftonline.com/consumers/oauth2/v2.0/devicecode" \
  -d "client_id=14d82eec-204b-4c2f-b7e8-296a70dab67e" \
  -d "scope=Files.ReadWrite.All%20offline_access%20openid%20profile"

# → Donner à l'utilisateur : le code ET le lien https://www.microsoft.com/link
# → Dire explicitement : "Va sur https://www.microsoft.com/link, entre le code XXXXXX, 
#    connecte-toi avec user@example.com, puis dis-moi 'ok'"

# Étape 2 : Échanger le device_code contre un token
curl -s -X POST "https://login.microsoftonline.com/consumers/oauth2/v2.0/token" \
  -d "grant_type=urn:ietf:params:oauth:grant-type:device_code" \
  -d "client_id=14d82eec-204b-4c2f-b7e8-296a70dab67e" \
  -d "device_code=<DEVICE_CODE>"
```

### Stockage du token

**🚨 Ne pas utiliser `pass insert --multiline`** — il tronque les tokens JWT (~2000 chars) à ~13 caractères.

Stocker dans `~/.config/onedrive_token.json` :

```python
token_obj = {
    "access_token": "<token>",
    "refresh_token": "<refresh>",
    "client_id": "14d82eec-204b-4c2f-b7e8-296a70dab67e",
    "expires_at": time.time() + 3600,
}
```

Le fichier est lu en priorité par `onedrive.py` (fallback sur `pass onedrive/token`).

## Approche secondaire : Composio CLI

### Opérations clés via Composio

**Lister dossiers racine :**
```bash
~/.composio/composio execute ONE_DRIVE_ONEDRIVE_FIND_FOLDER -d '{"folder":"/"}'
```

**Créer un dossier (contournement) :**
```bash
# Copier un dossier vide template ("Pièces jointes", 0 items)
~/.composio/composio execute ONE_DRIVE_COPY_ITEM \
  -d '{"item_id":"YOUR_DRIVE_ID!sb6db4f1de842436e81f0f3482f702eac","name":"Nouveau"}'
# Avec parent_reference :
~/.composio/composio execute ONE_DRIVE_COPY_ITEM \
  -d '{"item_id":"...","name":"SousDossier","parent_reference":{"id":"<parent_id>","driveId":"YOUR_DRIVE_ID"}}'
```

**Quota :**
```bash
~/.composio/composio execute ONE_DRIVE_GET_DRIVE -d '{"drive_id":"YOUR_DRIVE_ID"}'
```

### Pièges Composio

- **🚨 `composio link` ne fonctionne PAS en headless (VPS sans navigateur)** — La commande `composio link one_drive` tente d'ouvrir un navigateur graphique pour l'OAuth. Sur un VPS headless, elle crée des connexions fantômes `INITIALIZING` sans produire d'URL utilisable. Même avec `--no-wait`, aucune URL n'est affichée. **Ne pas utiliser Composio pour créer ou reconnecter des connexions sur le VPS.** Utiliser le Device Code Flow à la place — c'est fiable, headless-compatible, et produit un token permanent.
- **🚨 Connexions Composio qui expirent** — Une connexion `EXPIRED` ne peut PAS être réactivée sans `composio link`, qui est cassé en headless (cf. ci-dessus). Si une connexion school expire, la seule solution fiable est de basculer sur le Device Code Flow direct. Ne pas perdre de temps à essayer de réactiver une connexion EXPIRED via Composio.
- **COPY_ITEM asynchrone** — retourne 202. Attendre ~2s avant DELETE.
- **DOWNLOAD_FILE_BY_PATH retourne un JSON S3** — extraire `content.s3url`.
- **FIND_FOLDER ne liste que les dossiers**, pas les fichiers.
- **CREATE_TEXT_FILE ne crée pas les dossiers parents** — 404 si le parent n'existe pas.
- **`composio execute` ne permet pas de choisir la connexion** — utilise toujours la connexion ACTIVE par défaut. Impossible de sélectionner une connexion spécifique avec `--connection`. Pour cibler une connexion précise, il faut que ce soit la seule ACTIVE.

## `scripts/onedrive.py` / `scripts/onedrive_school.py` — CLI OneDrive

Deux scripts identiques, tokens différents :

```bash
# Perso
python3 ~/.hermes/skills/productivity/onedrive/scripts/onedrive.py ls /path
# Scolaire
python3 ~/.hermes/skills/productivity/onedrive/scripts/onedrive_school.py ls /path

# Commandes communes (identiques pour les deux) :
python3 ~/.hermes/skills/productivity/onedrive/scripts/onedrive.py ls /path --json    # Sortie JSON
python3 ~/.hermes/skills/productivity/onedrive/scripts/onedrive.py mkdir /path
python3 ~/.hermes/skills/productivity/onedrive/scripts/onedrive.py mv /src /dst
python3 ~/.hermes/skills/productivity/onedrive/scripts/onedrive.py rm /path
python3 ~/.hermes/skills/productivity/onedrive/scripts/onedrive.py upload /local/file /dest/
python3 ~/.hermes/skills/productivity/onedrive/scripts/onedrive.py download /remote/file /tmp/local.pdf
python3 ~/.hermes/skills/productivity/onedrive/scripts/onedrive.py info /path
python3 ~/.hermes/skills/productivity/onedrive/scripts/onedrive.py quota
```

### Corrections critiques appliquées

1. **Listage des sous-dossiers** — Ajout de `:/children` au endpoint (avant : `/root:/path` → après : `/root:/path:/children`). Sans ça, tous les sous-dossiers retournent vide.
2. **Download (FIXED 2026-06-02)** — Utilisait l'endpoint `/content` (retourne 401 même avec un token valide) + `replace()` ASCII-only. Fix : GET l'item pour extraire `@microsoft.graph.downloadUrl` (URL pré-signée, pas d'auth nécessaire) + `urllib.parse.quote()` pour l'encodage unicode.
3. **Upload/Write/Info (FIXED 2026-06-02)** — Utilisaient le chemin brut sans `quote()`, plantaient sur les accents et espaces. Fix : `quote(path, safe="/")` dans `cmd_write`, `cmd_info`, et `cmd_upload`.
4. **Token storage** — Lit depuis `~/.config/onedrive_token.json` en priorité (fallback `pass onedrive/token`). Le refresh token est automatiquement sauvegardé dans le fichier JSON (pas dans pass qui tronque).
5. **Quota signature fix (FIXED 2026-06-12)** — `cmd_quota(token_data)` → `cmd_quota(args, token_data)`. Cohérence avec le dispatch de `main()`.
6. **Large file upload (ADDED 2026-06-12)** — Upload >4 Mo via upload session Graph API (`upload_large()`). Chunks de 10 MiB, création de session + PUT incrémental. Voir `references/large-file-upload.md`.

## Pièges

0. **⛔ Ne jamais re-proposer une solution déjà testée et échouée** — Si l'utilisateur dit qu'une approche ne marche pas (ex: rclone OAuth, création d'app Azure, `composio proxy`), ne pas la suggérer à nouveau. Chercher une alternative.
1. **🚨 `pass insert --multiline` tronque les tokens** — Les JWT font ~2000 chars. `pass` avec `--multiline` tronque à ~13 chars. Utiliser `~/.config/onedrive_token.json` (fichier JSON plat). `onedrive.py` lit ce fichier en priorité.
2. **🚨 L'endpoint `/content` retourne 401 même avec un token valide** — Utiliser `@microsoft.graph.downloadUrl` des métadonnées (GET `/root:/path` → champ `@microsoft.graph.downloadUrl` → GET sans auth).
3. **Device Code Flow : bon client_id** — Utiliser `14d82eec-204b-4c2f-b7e8-296a70dab67e` (Microsoft Graph Command Line Tools). Le client_id Azure CLI (`04b07795-...`) échoue avec "first party application" sur les comptes perso.
4. **Device Code Flow : être explicite avec l'utilisateur** — Dire exactement : le code, le lien, le compte à utiliser, et le mot-clé attendu ("ok"/"go"/"c'est bon"). L'utilisateur ne doit pas deviner ce qu'on attend.
5. **🐛 Encoding des accents (FIXED 2026-05-31)** — `cmd_mv`, `cmd_rm`, `cmd_ls` utilisaient du `.replace()` ASCII-only → `UnicodeEncodeError` sur `Traités`, `é`, etc. Fix : `from urllib.parse import quote; quote(path, safe="/")` dans les 3 fonctions. Tout OneDrive gère maintenant les accents.
6. **🐛 `rm` NameError bug (FIXED 2026-05-31)** — Variable `item` was undefined at line 276. Fixed: `if not result:` instead of `if not item:`, and `result['id']` replaces `item['id']`.
7. **🐛 `mkdir` encoding accents (FIXED 2026-06-01)** — `cmd_mkdir` n'utilisait pas `urllib.parse.quote` → `UnicodeEncodeError` sur dossiers avec accents. Fix : `parent_encoded = quote(parent_clean, safe="/")` (identique à `cmd_mv`/`cmd_rm`).
8. **🚨 `mkdir` crée `Nom 1`, `Nom 2` à cause de `conflictBehavior: rename`** — Quand `mkdir` est appelé sur un dossier qui existe déjà, OneDrive crée un doublon (`Traités 1`, `Traités 2`). **Ne JAMAIS appeler `mkdir` sans vérifier d'abord que le dossier n'existe pas.** Mais attention : `ls()` retourne `[]` pour un dossier vide ET `None` pour un dossier inexistant — donc utiliser `if ls(path) is None:` (pas `if not ls(path):` qui traite un dossier vide comme inexistant). Le `conflictBehavior: rename` est laissé en place (utile en cas de conflit légitime), le garde-fou est le check `is None`.
9. **🐛 Download patch (2026-06-02)** — `cmd_download` utilise maintenant `@microsoft.graph.downloadUrl` au lieu du `/content` endpoint. Plus de 401, plus d'erreur d'encodage.
9. **Scheduler Hermes : `every 1m` / `every 10m` ne déclenche pas** — utiliser `every 30m` minimum ou un cron classique (`0 */2 * * *`). Les intervalles courts semblent ignorés par le scheduler.
10. **Heures : toujours UTC+2 (Bruxelles)** — Convertir systématiquement avant de donner une heure à l'utilisateur. Ne jamais donner d'heure en UTC.
11. **🐛 `upload` fails on filenames with spaces/parentheses** — `onedrive.py upload` casse sur `Fiscal_file (1).pdf`. ⚠️ **Ne PAS renommer le fichier** (ancien conseil erroné) : le vrai fix est le **PUT Graph direct avec `urllib.parse.quote(path, safe="/")`** qui gère espaces/accents/parenthèses sans broncher. Voir `references/direct-graph-api.md` section "Upload / overwrite via PUT /content". Le PUT sur un chemin existant écrase le fichier (pas de doublon "Nom 1").
12. **🐛 `download` plante sur les accents AVANT le réseau** — `onedrive.py download` lève `UnicodeEncodeError: 'ascii' codec can't encode character '\xe9'` sur tout chemin avec accent, EN PLUS du 401 sur `/content`. Contourner via `@microsoft.graph.downloadUrl` + `quote()` (voir `references/direct-graph-api.md`). Si un `ls --json` a déjà été fait, chaque item porte déjà son `downloadUrl` → télécharger direct sans GET métadonnées.
12. **🐛 `cmd_quota` signature bug (FIXED 2026-06-12)** — `cmd_quota(token_data)` prenait 1 arg au lieu de 2, cassant `quota` quand appelé via `main()`.
13. **🐛 `upload` path quirk — trailing destination creates nesting**
14. **🐛 `cmd_write` missing `def` — causes `NameError` on script load** — The `def cmd_write(args, token_data):` line was accidentally deleted, leaving orphaned function body and docstring. This prevents the entire script from loading (the `commands` dict references `cmd_write` which is undefined at module scope). Fix: insert `def cmd_write(args, token_data):` before the `"""Create/overwrite a text file."""` docstring. — When calling `onedrive.py upload /local/file /remote/path/file.html`, the script creates `file.html` as a **folder** and nests the actual file inside it (`/remote/path/file.html/file.html`). The `ls` output shows `📁 file.html` instead of `📄 file.html`. Fix: move the file up with `onedrive.py mv /remote/path/file.html/file.html /remote/path/file.html` then delete the now-empty folder. Safer: pass the folder path with trailing `/` and let the script keep the original filename.
14. **🐛 `cmd_write` missing `def` (FIXED 2026-06-12)** — Line 568 reference `"write": cmd_write` had no corresponding function definition — `def cmd_write(args, token_data):` was accidentally deleted. Fixed by re-adding the `def` line before the docstring.
15. **Token refresh pattern** — Quand le token expire (401), le script `onedrive.py` a un refresh intégré. Mais en usage direct Graph API, faire :
    ```python
    import json, urllib.request, urllib.parse
    with open("~/.config/onedrive_token.json") as f: t = json.load(f)
    data = urllib.parse.urlencode({"grant_type":"refresh_token","refresh_token":t["refresh_token"],"client_id":t["client_id"]}).encode()
    req = urllib.request.Request("https://login.microsoftonline.com/consumers/oauth2/v2.0/token", data=data, method="POST")
    new = json.loads(urllib.request.urlopen(req).read())
    t["access_token"] = new["access_token"]
    t["refresh_token"] = new.get("refresh_token", t["refresh_token"])
    with open("~/.config/onedrive_token.json","w") as f: json.dump(t, f)
    ```
    ```
    ```python
    from urllib.parse import quote
    url = f"https://graph.microsoft.com/v1.0/me/drive/root:{quote(path, safe='/')}:/content"
    req = urllib.request.Request(url, data=open(local,"rb").read(), method="PUT")
    req.add_header("Authorization", f"Bearer {token}")
    urllib.request.urlopen(req)  # renvoie l'item JSON (id, size) si OK
    ```

13. **🐛 `cmd_write` missing function definition (FIXED 2026-06-13)** — La ligne `def cmd_write(args, token_data):` a disparu du script, causant `NameError: name 'cmd_write' is not defined` sur tous les appels. Le corps de la fonction (docstring + code) était présent mais le `def` avait sauté. Fix : insérer `def cmd_write(args, token_data):` avant la docstring.

14. **🚨 Comptes schools/entreprise → tenant `common` pas `consumers`** — Le Device Code Flow pour les comptes perso utilise `login.microsoftonline.com/consumers`. Pour les comptes schools (Office 365 Education) ou entreprise, utiliser `login.microsoftonline.com/common`. Les scopes sont identiques. L'appli Microsoft Graph Command Line Tools (`14d82eec-...`) fonctionne pour les deux types de comptes.

15. **🐛 Large file upload maintenant supporté (FIXED 2026-06-12)** — `onedrive.py upload` gère les fichiers >4 Mo via upload session Graph API (chunks de 10 MiB, fonction `upload_large()`). Ne plus rediriger vers le web UI. Voir `references/large-file-upload.md` pour la recette standalone et les détails de l'API upload session.
16. **🐛 `cmd_write` missing `def` line (FIXED 2026-06-12)** — Le `def cmd_write(args, token_data):` a été accidentellement supprimé
17. **🚨 Device Code Flow en 2 appels : le `device_code` est perdu entre deux `terminal()`** — Chaque appel `terminal()` est un process séparé, donc les variables ne persistent pas. Pattern fiable : dans un `execute_code()`, faire la 1ère requête (devicecode) → sauver `device_code` dans `/tmp/henallux_device_code.json` → dire à l'utilisateur d'aller s'authentifier → quand il dit "ok", dans un 2ème `execute_code()`, relire le fichier et faire l'échange token. Sans le fichier temporaire, le `device_code` est perdu et il faut recommencer.

18. **🐛 `execute_code()` tronque le code contenant des paths longs** — Les chemins comme `/home/hermes/.config/onedrive_token_school.json` sont parfois tronqués en `/hom...` dans les scripts inline `execute_code()`. Résultat : `NameError` ou tokens non trouvés. Solution : toujours écrire les scripts dans un fichier avec `write_file` ou `terminal()` heredoc, PUIS les exécuter avec `terminal()`.

19. **🔄 Cross-account transfer (perso → school)** — Pour déplacer des fichiers entre deux comptes OneDrive : (1) lister la source avec le token source, (2) extraire les `@microsoft.graph.downloadUrl` (pas d'auth nécessaire), (3) télécharger chaque fichier, (4) uploader vers la destination avec le token destination. Pour les fichiers >4 Mo, utiliser l'upload session API. Voir `references/cross-account-transfer.md` pour le script complet.

20. **409 Conflict sur `mkdir` = déjà existant** — Quand l'API Graph retourne 409 sur une création de dossier, c'est que le dossier existe déjà — pas une erreur à corriger. C'est le comportement normal après la 1ère exécution.

21. **🚨 Tenant school : rename PATCH → 403 Forbidden** — Les tenants schools (Entra ID Education) peuvent bloquer le rename via `PATCH /items/{id}` avec `{"name": "nouveau"}` (403 Forbidden). Contournement : créer les dossiers avec des noms simples (`_Gestion`, `_Fiches`, `_Elec`) puis renommer manuellement dans l'UI OneDrive.

22. **🚨 Tenant school : `root:/path` → 404 fréquents** — Sur le drive school (type `business`), l'endpoint path-based `root:/chemin/avec/accents:/children` retourne souvent 404 même quand le dossier existe. L'endpoint ID-based `items/{id}/children` est fiable. Pour les opérations schools, privilégier systématiquement les IDs d'items plutôt que les chemins.

   **Workaround concret — listing + download par ID** (validé 14/06/2026) :
   ```python
   import json, urllib.request, urllib.parse
   with open('/home/hermes/.config/onedrive_token_school.json') as f:
       token = json.load(f)['access_token']
   
   path = 'Cours/B2/instru-capteurs/syllabus'
   encoded = urllib.parse.quote(path, safe='/')
   
   # 1. Obtenir l'ID du dossier via root:/path (marche pour les métadonnées, pas pour /children)
   req = urllib.request.Request(
       f'https://graph.microsoft.com/v1.0/me/drive/root:/{encoded}',
       headers={'Authorization': f'Bearer {token}'}
   )
   folder = json.loads(urllib.request.urlopen(req).read())
   folder_id = folder['id']
   
   # 2. Lister les enfants par ID (fiable)
   req2 = urllib.request.Request(
       f'https://graph.microsoft.com/v1.0/me/drive/items/{folder_id}/children?$top=200',
       headers={'Authorization': f'Bearer {token}'}
   )
   children = json.loads(urllib.request.urlopen(req2).read())
   
   # 3. Télécharger un fichier via downloadUrl (pas d'auth)
   for item in children['value']:
       dl_url = item.get('@microsoft.graph.downloadUrl')
       if dl_url and 'chapitres' in item['name'].lower():
           with open(f'/tmp/{item["name"]}', 'wb') as f:
               f.write(urllib.request.urlopen(urllib.request.Request(dl_url)).read())
   ```

23. **🚨 Tenant school : `$filter=name eq 'valeur'` → 400 si accents/espaces** — Les filtres OData avec des noms accentués ou espacés échouent (400 Bad Request) sur les drives schools. Contournement : lister tous les enfants (`$top=200`) puis filtrer côté client.

24. **🔄 Batch transfer → refresh token avant de lancer** — Pour des transferts de 100+ fichiers, le token peut expirer en cours de route. Toujours rafraîchir le token juste avant le batch, et préférer `execute_code()` (session persistante) à `terminal()` (perte d'état).

25. **🐛 Paths longs dans `execute_code()` → troncation** — Les paths comme `/home/hermes/.config/onedrive_token_school.json` sont parfois tronqués en `/hom...` par `execute_code()`. Solution : écrire le script dans un fichier via `write_file`, puis l'exécuter avec `terminal()`.

26. **🚨 Tenant school : dossiers fantômes après suppression** — Après suppression d'un dossier via l'API, le nom reste réservé (probablement dans la corbeille). Recréer avec le même nom → 409 Conflict + `conflictBehavior: rename` → `Nom 1`, `Nom 2`. Contournement : utiliser le dossier suffixé (ex: `Gestion administrative 1`) et renommer dans l'UI.

27. ~~**Token swap pour `onedrive.py` (school)**~~ — **OBSOLÈTE** : utiliser `onedrive_school.py` à la place. Plus besoin de swapper les tokens.

28. **📤 Upload massif school : `onedrive_school.py upload`** — Pour les transferts vers le school (espaces, accents), `onedrive_school.py upload` est fiable. Le pattern gagnant : télécharger depuis le perso via `@microsoft.graph.downloadUrl` (pas d'auth) → sauvegarder en `/tmp` avec le bon nom → uploader avec `onedrive_school.py upload`.

29. **🚨 Dossiers Teams invisibles à l'API Graph mais accessibles via le drive SharePoint** — Les dossiers partagés depuis Teams apparaissent dans l'UI OneDrive mais ne sont PAS listés par `/children`, `/delta`, `/shares`, ou `/sharedWithMe`. **Contournement découvert le 13/06/2026** : (1) via SharePoint REST API, lire `A2ODExtendedMetadata` du fichier raccourci pour extraire `site_id`, (2) via Graph API, `GET /sites/{site_id}/drives` pour trouver le drive, (3) utiliser `GET /drives/{drive_id}/root:/.../children` pour CRUD normal. La manipulation via UI reste le fallback simple. Voir `references/teams-shared-folders.md` pour le workflow complet.

30. **🚨 `conflictBehavior: replace` sur dossier Teams → fichier 0 octet** — Si on force un `replace` sur un nom de dossier Teams, l'API crée un fichier vide au lieu d'écraser. Symptôme : `info` montre `Type: File` avec `Size: 0`. Fix : supprimer le fichier (`rm`), recréer en dossier (`mkdir`). Le dossier Teams original reste intact (invisible à l'API).

31. **🚨 `onedrive_school.py` refresh → tenant `common`, pas `consumers`** — La fonction `refresh_token()` dans `onedrive.py` utilise `consumers` en dur pour l'URL de refresh. Pour le school, `onedrive_school.py` doit utiliser `common`. Sans ce fix, le refresh token échoue avec `AADSTS7000012: The grant was obtained for a different tenant`. Vérifié et corrigé le 13/06/2026.

32. **🚨 SharePoint REST API nécessite un token SPO (pas Graph)** — La SharePoint REST API (`_api/web/...`) rejette le token Graph (401). Il faut un token avec scope `https://{tenant}-my.sharepoint.com/.default`. S'obtient via le même refresh_token mais avec un scope différent. Voir `references/teams-shared-folders.md` pour le code.

33. **🚨 423 Locked = fichier ouvert côté utilisateur** — Si un upload/PUT retourne 423 Locked, le fichier est ouvert dans Excel/Word sur le poste de l'utilisateur. Contournement : uploader avec un nom suffixé (`_v2.xlsx`) et demander à l'utilisateur de fermer le fichier original avant de le remplacer.

## Préférences de livraison

- **Documents schools (cours, fiches, vocabulaire)** : livrer en **PDF propre**, pas en Markdown brut. Conversion MD → HTML → PDF via `markdown2` + Playwright Chromium. Voir `scripts/md_to_pdf.py`.
- Fichiers administratifs, scans, photos : format natif.

- `references/large-file-upload.md` — Upload >4 Mo via resumable upload session Graph API
- `references/multi-account.md` — Multi-comptes : perso iCloud + school Hénallux, Device Code Flow avec tenant `common`.
- `references/device-code-flow.md` — Device Code Flow : client_id qui marche, curl, stockage JSON.
- `references/token-setup.md` — Setup token legacy (dépannage Graph Explorer).
- `references/composio-connection.md` — Détails connexion Composio + inventaire outils.
- `references/direct-graph-api.md` — Download via `@microsoft.graph.downloadUrl` (contourne 401 du `/content`) et Move via PATCH `/items/{id}` (contourne bugs encoding de `cmd_mv`).
- `references/large-file-upload.md` — Upload >4 Mo via resumable upload session Graph API
- `references/cross-account-transfer.md` — Transfert massif entre deux comptes OneDrive (perso → school)
- `references/school-tenant-restrictions.md` — Restrictions du tenant school Hénallux (rename 403, paths 404, filtres OData) et contournements
- `references/teams-shared-folders.md` — Dossiers partagés depuis Teams : invisibles à l'API Graph, contournements

## Vérification

- [ ] `python3 ~/.hermes/skills/productivity/onedrive/scripts/onedrive.py ls /` liste les dossiers racine (perso)
- [ ] `python3 ~/.hermes/skills/productivity/onedrive/scripts/onedrive_school.py ls /` liste les dossiers racine (school)
- [ ] `python3 ~/.hermes/skills/productivity/onedrive/scripts/onedrive.py quota` affiche l'espace (perso)
- [ ] `~/.config/onedrive_token.json` existe avec access_token + refresh_token
- [ ] `~/.config/onedrive_token_school.json` existe avec access_token + refresh_token
