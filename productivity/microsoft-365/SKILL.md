---
name: microsoft-365
description: "Microsoft 365 via Composio CLI + MCP — Outlook, OneDrive, Teams pour comptes scolaires et persos. Tenant MFA, device code OAuth, admin approval, alias UPN, cleanup limitations."
version: 1.4.0
author: hermes
metadata:
  hermes:
    tags: [microsoft, outlook, onedrive, teams, composio, graph-api, mcp, oauth, mfa]
prerequisites:
  commands: [composio]
  config_files:
    - ~/.composio/config.json
    - ~/.composio/user_data.json
---

# Microsoft 365 — Intégration via Composio

## Contexte

Intégration des services Microsoft scolaires et personnels via **Composio CLI + MCP**.

**Compte Composio :** user@gmail.com (org sacre2502_workspace)
**API key Composio :** YOUR_COMPOSIO_API_KEY
**Compte Hénallux :** student@university.be (Outlook + OneDrive + Teams)
**Compte Microsoft perso :** user@example.com

### Toolkits disponibles

| Toolkit | Slug | Statut | Outils | Compte lié |
|---|---|---|---|---|---|
| Outlook | `outlook` | ✅ 2 connexions | QUERY_EMAILS, LIST_FOLDERS, GET_MESSAGE, SEARCH, LIST_CALENDARS, LIST_EVENTS | `henallux` (alias technique, voir ⚠️ ci-dessous) + `sulu-feel` (alias technique vide) |
| OneDrive | `one_drive` | ✅ Connecté | FIND_FOLDER, GET_ITEM, DOWNLOAD, COPY, DELETE, CREATE_LINK, SEARCH | ⚠️ Pointe vers **iCloud perso** (`user@example.com`), PAS le Hénallux |
| Teams | `microsoft_teams` | ⏳ Admin approval | CHATS, MESSAGES, USERS, TEAMS | — |

### ⚠️ Piège : Device code flow Azure CLI ne marche pas sur les tenants scolaires

Le client ID Azure CLI (`04b07795-8ddb-461a-bbee-02f9e1bf7b46`) est une **app first-party Microsoft**. Sur un tenant scolaire Hénallux, son device code flow ne fonctionne QUE pour le scope `.default` — dès qu'on demande des scopes spécifiques comme `Mail.Read`, on obtient :

```
AADSTS65002: Consent between first party application '04b07795-8ddb-461a-bbee-02f9e1bf7b46'
and first party resource '00000003-0000-0000-c000-000000000000' must be configured via
preauthorization
```

**Ne PAS perdre de temps avec cette approche.** Les seuls moyens d'accéder à la vraie boîte Hénallux sont :
- **Composio** (app approuvée par l'admin Welschen — la connexion OAuth doit aboutir sur le vrai tenant)
- **Navigateur utilisateur direct** (outlook.office.com depuis le PC/Surface d'Antoine, pas depuis le VPS dont le browser timeout)
- **Sessions passées via `session_search()`** — les infos déjà extraites dans des sessions précédentes

### ⚠️ Problème connu : alias UPN multiple

Microsoft peut attribuer un **alias technique** (`outlook_XXXXX@outlook.com`) au lieu de l'email réel lors de l'OAuth. **5 signaux pour détecter l'alias :**

| Signal | Ce qu'on voit | Comment |
|--------|--------------|--------|
| **1. `@odata.context`** | `users('outlook_YOUR_DRIVE_ID%40outlook.com')` dans la réponse JSON | L'alias est directement dans l'URL du contexte Graph |
| **2. `OUTLOOK_SEARCH_MESSAGES`** | `"Search does not work with @hotmail.com or @outlook.com personal accounts"` | La recherche est bloquée sur les comptes perso/alias |
| **3. Contenu de l'inbox** | 3 emails max, tous de `no-reply@microsoft.com` (anniversaires Outlook) | Aucun vrai email — c'est une boîte factice |
| **4. Format de l'alias** | `outlook_<16ch HEX>@outlook.com` | Pattern fixe : `outlook_` + hex + `@outlook.com` |
| **5. Scope OAuth réduit** | Pas de `profile openid email` dans le scope | Les alias n'ont que `Calendars.Read, Mail.Read, User.Read` — pas les scopes identité |

**Procédure de vérification rapide :**

```bash
# 1. Lister TOUS les comptes Outlook actifs
composio link outlook --list | grep -E '(alias|word_id|totalItemCount|status)'
# Si plusieurs ACTIVE → il faut identifier le bon

# 2. Lister les dossiers du compte par défaut
composio execute "OUTLOOK_LIST_MAIL_FOLDERS" -d '{}'
# Si Boîte de réception a totalItemCount=3 → ALIAS

# 3. Tenter une recherche — l'erreur confirme
composio execute "OUTLOOK_SEARCH_MESSAGES" -d '{"query":"test","size":10}'
# Si "does not work with @hotmail.com or @outlook.com" → ALIAS confirmé
```

**⚠️ Ne PAS essayer de forcer l'user_id dans les params :** Passer le `word_id` de la connexion (ex: `outlook_assart-avowed`) en `user_id` donne `ErrorInvalidUser` (code 404). Le paramètre `user_id` des outils Outlook n'accepte pas les connexions Composio — il attend un UPN Microsoft réel.

### 🚨 Piège : deux comptes ACTIFS — Composio peut switch le défaut aléatoirement

Quand tu fais `composio link outlook --no-wait --alias henallux` pour reconnecter, le NOUVEAU compte peut AUSSI tomber sur l'alias technique. Résultat : **deux comptes ACTIFS**, tous les deux des alias, tous les deux avec 3 emails. Le vrai tenant Hénallux n'est pas accessible via cette méthode.

**Procédure quand plusieurs ACTIVE existent :**

```python
# Script pour identifier le bon compte
import subprocess, json, re, os

env = {**os.environ, 'PATH': f'{os.path.expanduser("~/.composio")}:{os.environ.get("PATH", "")}'}

# 1. Lister les comptes
r = subprocess.run(['composio', 'link', 'outlook', '--list'], capture_output=True, text=True, timeout=15, env=env)
m = re.search(r'\{.*\}', r.stdout, re.DOTALL)
data = json.loads(m.group())
accounts = data.get('items', [])

# 2. Pour chaque compte ACTIF, tester
for acc in accounts:
    if acc['status'] != 'ACTIVE':
        continue
    word_id = acc['word_id']
    alias = acc.get('alias', 'pas d alias')
    ca_id = acc['id']
    scope = acc.get('data', {}).get('scope', '')
    has_identity_scope = 'profile' in scope and 'openid' in scope
    
    # Tester le compte
    r2 = subprocess.run(['composio', 'execute', 'OUTLOOK_LIST_MAIL_FOLDERS', '-d', '{}'],
                       capture_output=True, text=True, timeout=15, env=env)
    m2 = re.search(r'\{.*\}', r2.stdout, re.DOTALL)
    if m2:
        result = json.loads(m2.group())
        if result.get('successful'):
            for folder in result['data'].get('value', []):
                if 'réception' in folder['displayName'] or 'inbox' in folder['displayName'].lower():
                    total = folder['totalItemCount']
                    unread = folder['unreadItemCount']
                    print(f"{word_id:30s} | alias={alias:10s} | inbox: {total:>4} total, {unread:>4} unread | identity_scope={has_identity_scope}")
```

**Clés d'identification du vrai compte :**
- **totalItemCount > 3** dans la boîte de réception → probablement le vrai
- **Scope avec `profile`, `openid`, `email`** → scope identité complet
- **Un alias `henallux`** n'est pas un garant — la connexion peut avoir l'alias mais pointer vers l'alias technique

**Si les deux comptes ACTIFS sont des alias :** Tu ne peux pas forcer le bon compte via Composio. Le seul moyen est de :
1. Naviguer vers le **portail Outlook Web** (`outlook.office.com`) avec le vrai compte Hénallux
2. Lire les emails directement depuis l'interface utilisateur
3. Ou utiliser `session_search()` pour retrouver les infos déjà extraites dans des sessions passées

### ⚠️ Réflexe : session_search() avant re-diagnostic complet

Avant de refaire tout le diagnostic d'un problème déjà rencontré :

Interroger les sessions passées par mot-clé + métrique clé (ex: "henallux 1199 outlook inbox composio", "outlook henallux folders boite reception"). Les sessions passées contiennent les solutions, les IDs de comptes, et le contexte déjà établi. Tu as peut-être déjà résolu le problème dans une session précédente.

**Solution de contournement (envisagée, pas testée) :** Si les deux comptes ACTIFS sont des alias, déconnecter et tenter une reconnexion en utilisant un **navigateur sur la machine locale d'Antoine** via le tunnel ngrok/browser, pour s'assurer que l'OAuth aboutisse sur le vrai tenant Hénallux. Le browser flow force Microsoft à proposer le vrai compte si l'utilisateur est connecté dessus dans son navigateur.

### ⚠️ OneDrive Composio pointe vers iCloud, pas Hénallux

La connexion OneDrive via Composio est liée à la **même session OAuth que le premier Outlook**. Résultat : quand on liste les dossiers, le contexte Graph montre `user@example.com` et non `student@university.be`.

Pour avoir OneDrive scolaire (Hénallux), il faut une **connexion séparée** :

```bash
composio link one_drive --no-wait --alias henallux
```

Cela nécessitera une nouvelle approbation admin si le tenant bloque.

## Style de communication (Antoine)

Concis, direct, français. Ne pas sur-expliquer. Livrer les résultats sans blabla.
Utiliser des ordres directs ("supprime", "crée", "liste"). Exécuter immédiatement
sans demander confirmation pour des actions déjà demandées. Si besoin d'approbation,
toujours utiliser `clarify()` avec des boutons QCM.

## Connexion

### Tenant Microsoft avec MFA (comptes scolaires Hénallux)

Les tenants scolaires/entreprises (comme Hénallux, tenant ID `YOUR_TENANT_ID`) bloquent l'authentification par mot de passe simple et nécessitent **OAuth2 avec MFA**.

**Trouver le tenant ID :**
```bash
curl -s "https://login.microsoftonline.com/henallux.be/.well-known/openid-configuration" | python3 -c "import sys,json; print(json.load(sys.stdin).get('issuer',''))"
# → https://sts.windows.net/YOUR_TENANT_ID/
```

**Device code flow — l'utilisateur doit autoriser depuis son navigateur :**
```bash
# 1. Lien d'autorisation — le user ouvre dans son navigateur
composio link <toolkit> --no-wait
# → redirect_url: https://connect.composio.dev/link/lk_XXXXXX

# 2. Ouvrir L'URL dans le navigateur, se connecter avec le compte scolaire
# 3. Si "Votre administrateur doit approuver" → l'admin tenant doit autoriser
#    l'application dans Azure AD → Applications d'entreprise → Composio → Approuver

# 4. Une fois approuvé, la connexion passe du status CREATED à ACTIVE
composio link <toolkit> --list
# → status: "ACTIVE" ✅
```

### 1. Vérifier l'état

**⚠️ Outlook Web (outlook.office.com) ne charge PAS depuis le browser du VPS —** le site Microsoft timeout systématiquement (>60s). Pour interagir avec l'interface web Outlook, il faut soit :
- Le faire depuis le navigateur **local** d'Antoine (Surface/PC)
- Utiliser Composio (si la connexion pointe vers le bon compte)

```bash
export PATH="$HOME/.composio:$PATH"
composio connections list
```

### 2. Connecter Outlook / OneDrive / Teams

```bash
# Outlook
composio link outlook --no-wait
# → URL: https://connect.composio.dev/link/lk_XXXXXX

# OneDrive  
composio link one_drive --no-wait

# Teams (nécessite approbation admin)
composio link microsoft_teams --no-wait
```

## Intégration MCP Hermes

Pour rendre les outils Outlook disponibles directement dans Hermes (sans passer par `composio execute`) :

```yaml
# ~/.hermes/config.yaml
mcp_servers:
  composio_outlook:
    url: "https://connect.composio.dev/mcp"
    headers:
      x-consumer-api-key: "uak_<VOTRE_API_KEY>"
    connect_timeout: 60
    timeout: 180
```

**L'API key est dans** `~/.composio/user_data.json` :
```json
{"api_key": "uak_...", "base_url": "https://backend.composio.dev", ...}
```

Après ajout → redémarrer Hermes. Les outils apparaîtront avec le préfixe `mcp_composio_outlook_*`.

## Nettoyage Outlook — Limitations

La boîte Outlook via Composio n'a PAS d'outil de suppression d'email (ni `OUTLOOK_MOVE_TO_TRASH`, ni `OUTLOOK_PERMANENT_DELETE_MESSAGE`).

Pour lister les emails à supprimer :
```bash
composio execute "OUTLOOK_QUERY_EMAILS" -d '{"top":200,"folder":"inbox","select":["id","subject","from","receivedDateTime"],"orderby":"receivedDateTime desc"}'
```

### 3. Connecter OneDrive

```bash
# Obtenir l'URL d'autorisation
composio link one_drive --no-wait
# → redirect_url: https://connect.composio.dev/link/lk_XXXXXX
```

### 4. Nettoyer les connexions expirées

Les connexions `EXPIRED` ne s'enlèvent pas facilement avec `composio connections list`/`remove`.
**Confirmé : `composio connections remove <word_id>` retourne exit 0 mais ne supprime rien.**
Ne pas bloquer dessus — seule la connexion ACTIVE compte en pratique. Les connexions EXPIRED
sont des orphelins inoffensifs qui n'empêchent pas de nouvelles connexions.

## Outils Teams disponibles

via `composio execute "MICROSOFT_TEAMS_*"` :

| Tool | Usage |
|---|---|
| `MICROSOFT_TEAMS_CHATS_GET_ALL_CHATS` | Lister toutes les conversations |
| `MICROSOFT_TEAMS_TEAMS_POST_CHAT_MESSAGE` | Envoyer un message dans un chat |
| `MICROSOFT_TEAMS_TEAMS_CREATE_CHAT` | Créer un nouveau chat |
| `MICROSOFT_TEAMS_LIST_USERS` | Lister les utilisateurs |
| `MICROSOFT_TEAMS_GET_MY_PROFILE` | Mon profil Teams |
| `MICROSOFT_TEAMS_LIST_USER_CHAT_MEMBERS` | Membres d'un chat |
| `MICROSOFT_TEAMS_SEND_ACTIVITY_NOTIFICATION` | Notification d'activité |

### ⚠️ Limitation : accès Teams scolaire

Le tenant Hénallux bloque les apps tierces. La connexion Teams nécessite :
1. `composio link microsoft_teams --no-wait` → obtenir l'URL OAuth
2. L'utilisateur ouvre le lien et autorise
3. L'admin IT doit approuver l'application dans Azure AD
4. Une fois approuvée, le statut passe à ACTIVE

## Outils Outlook disponibles

via `composio execute "OUTLOOK_*"` :

| Tool | Usage |
|---|---|
| `OUTLOOK_LIST_MAIL_FOLDERS` | Lister les dossiers de la boîte |
| `OUTLOOK_QUERY_EMAILS` | Lire les emails récents (`top`, `folder`, `orderby`). Utiliser `select` pour limiter les champs |
| `OUTLOOK_SEARCH_MESSAGES` | Chercher des emails |
| `OUTLOOK_GET_MESSAGE` | Lire un email spécifique (body complet) |
| `OUTLOOK_LIST_CALENDARS` | Lister les calendriers |
| `OUTLOOK_LIST_EVENTS` | Lister les événements d'un calendrier |

### ⚠️ Pas d'outil de suppression

**Il n'y a PAS de tool composio pour supprimer/déplacer des emails Outlook — ni `OUTLOOK_MOVE_TO_TRASH`, ni `OUTLOOK_PERMANENT_DELETE_MESSAGE`, ni `OUTLOOK_DELETE_EMAIL`.** Même si `composio search` suggère « outlook delete trash » avec `OUTLOOK_PERMANENT_DELETE_MESSAGE`, ce tool **n'est pas disponible** dans le toolkit consumer actuel.

Les seules actions possibles sont lecture et recherche. Pour nettoyer une boîte :
- **Obligatoire** : l'utilisateur doit le faire depuis l'interface Outlook (web ou app)
- Alternative : Graph API directe avec token OAuth (`DELETE /me/messages/{id}`) si l'utilisateur a déjà généré un token sur Graph Explorer

### Exemple

```bash
composio execute "OUTLOOK_QUERY_EMAILS" -d '{"top":10,"folder":"inbox","orderby":"receivedDateTime desc","user_id":"me"}'
```

## Outils OneDrive disponibles

via `composio execute "ONE_DRIVE_*"` :

| Tool | Usage | Limitations |
|---|---|---|
| `ONE_DRIVE_ONEDRIVE_FIND_FOLDER` | Lister les **SOUS-DOSSIERS** d'un dossier (pas les fichiers !) | 🚨 Ne retourne QUE les dossiers, pas les fichiers |
| `ONE_DRIVE_GET_RECENT_ITEMS` | Lister fichiers + dossiers récents (max 200) | Trié par activité, pas par modif |
| `ONE_DRIVE_GET_ITEM` | Métadonnées d'un item par ID | — |
| `ONE_DRIVE_GET_ROOT` | Dossier racine du drive | — |
| `ONE_DRIVE_GET_DRIVE` | Infos et quota du drive | Nécessite drive_id |
| `ONE_DRIVE_DOWNLOAD_FILE_BY_PATH` | Télécharger fichier par chemin | Chemin relatif au root, sans / initial |
| `ONE_DRIVE_DOWNLOAD_FILE` | Télécharger fichier par item ID | — |
| `ONE_DRIVE_COPY_ITEM` | Copier un item (peut renommer) | ✅ Fonctionne pour copier dossiers |
| `ONE_DRIVE_DELETE_ITEM` | Supprimer (corbeille) | ✅ Fonctionne |
| `ONE_DRIVE_ONEDRIVE_CREATE_TEXT_FILE` | Créer fichier texte | Échoue si dossier parent n'existe pas |
| `ONE_DRIVE_CREATE_LINK` | Créer lien de partage | — |

## ⚠️ Limitations critiques (OneDrive)

1. **PAS de move/rename direct** — Mais contournable via `COPY_ITEM` + `DELETE_ITEM` (combo fiable, attendre ~2s entre les deux car COPY est asynchrone)
2. **PAS de dossier "Créer dossier" natif** — Workaround : `COPY_ITEM` depuis un dossier vide template (ex: "Pièces jointes")
3. **FIND_FOLDER ne liste QUE les dossiers** — Les fichiers sont invisibles. Utiliser `GET_RECENT_ITEMS` comme fallback.

## ✅ Accès direct au token OneDrive (fiable, sans Composio)

Pour les téléchargements de fichiers volumineux ou le listage complet, utiliser le token OAuth stocké dans `~/.config/onedrive_token.json` directement contre l'API Graph — **plus fiable que Composio** pour les opérations OneDrive :

```python
import json, os, urllib.request

with open(os.path.expanduser('~/.config/onedrive_token.json')) as f:
    token = json.load(f)
at = token['access_token']

# Lister les enfants d'un dossier (par ID)
url = f'https://graph.microsoft.com/v1.0/me/drive/items/{folder_id}/children'
req = urllib.request.Request(url)
req.add_header('Authorization', f'Bearer {at}')
resp = urllib.request.urlopen(req)
data = json.loads(resp.read())

# ⚠️ Téléchargement : utiliser curl -sL, pas urllib
# L'URL /content redirige (302) vers un CDN — urllib ne suit pas bien les redirects OAuth
import subprocess
subprocess.run([
    'curl', '-sL', '-o', '/tmp/monfichier.pdf',
    '-H', f'Authorization: Bearer ***    f'https://graph.microsoft.com/v1.0/me/drive/items/{item_id}/content'
])
```

**⚠️ Piège nom de dossier sur OneDrive :** Le dossier projet est `Henallux` (sans accent), pas `Hénallux`. Un dossier `Hénalluxxx` (avec accent) existe aussi mais contient des archives scolaires. L'encodage de l'URL (`/H%C3%A9nallux`) pointe vers le mauvais dossier.

## 📋 Rexel — Bons de livraison

Les bons de livraison Rexel sont sur OneDrive dans `Henallux/livraisons/REXEL_*.pdf`. Voir `references/rexel-delivery-notes.md` pour la procédure complète d'extraction (pdftotext), la structure des bons, les annotations critiques (`verkeerd geleverd`, `verkeerd in de doos`, `GRATUIT`), et le contact Rexel (Jean-François Petit).

### Exemples concrets

```bash
# Move un fichier (COPY + DELETE)
# 1. Trouver l'ID du fichier source
# 2. Copier avec nouveau nom/destination
composio execute ONE_DRIVE_COPY_ITEM -d '{"item_id":"<ID>","name":"nouveau_nom.pdf"}'
# 3. Attendre 2s
sleep 2
# 4. Supprimer l'original
composio execute ONE_DRIVE_DELETE_ITEM -d '{"item_id":"<ID_original>"}'
```

```bash
# Créer un dossier (copie d'un dossier vide)
EMPTY_ID=$(composio execute ONE_DRIVE_ONEDRIVE_FIND_FOLDER -d '{"folder":"/","name":"Pièces jointes"}' | grep -oP '"id":"\\K[^"]+')
composio execute ONE_DRIVE_COPY_ITEM -d "{\"item_id\":\"$EMPTY_ID\",\"name\":\"MonDossier\"}"

# Dans un sous-dossier :
composio execute ONE_DRIVE_COPY_ITEM -d '{"item_id":"<EMPTY_ID>","name":"MonDossier","parent_reference":{"id":"<PARENT_ID>","driveId":"<DRIVE_ID>"}}'
```

## ✅ Solution : rclone (legacy — conservé pour compatibilité, mais Composio est désormais suffisant)

**rclone** reste disponible si des opérations avancées (sync global, backup complet) sont nécessaires, mais pour les opérations quotidiennes (move, delete, rename, copy), **Composio suffit désormais** via `COPY_ITEM` + `DELETE_ITEM`.

### Installation

```bash
cd /tmp
curl -sLO https://downloads.rclone.org/rclone-current-linux-amd64.zip
unzip -q rclone-current-linux-amd64.zip
mkdir -p ~/.local/bin
cp rclone-v*/rclone ~/.local/bin/rclone
chmod +x ~/.local/bin/rclone
export PATH="$HOME/.local/bin:$PATH"
```

### ⚠️ Configuration OAuth (serveur headless) — Problème de "State did not match"

rclone nécessite une autorisation OAuth via navigateur. Sur un serveur headless :

```bash
# 1. Sur le serveur : lancer le serveur OAuth
rclone authorize "onedrive" --auth-no-open-browser

# 2. Sur la machine locale : tunnel SSH
ssh -L 53682:localhost:53682 hermes@your-server-ip

# 3. Ouvrir http://localhost:53682/auth dans le navigateur local
#    S'authentifier avec le compte Microsoft personnel

# Le token est stocké dans ~/.config/rclone/rclone.conf
```

**Piège "State did not match" :** Ce bug survient quand le processus `rclone authorize`
est **relancé** (volontairement ou par timeout) entre le moment où l'URL est générée
et le moment où le navigateur renvoie le code. Solution la plus fiable :

1. **Installer rclone sur la machine locale** (Windows/macOS) :
   ```powershell
   # Windows (PowerShell)
   winget install Rclone.Rclone
   # ou : https://rclone.org/downloads/
   ```
2. **Lancer `rclone authorize "onedrive"` sur la machine locale**
3. **Copier le token JSON** résultat vers le serveur
4. **Créer manuellement** `~/.config/rclone/rclone.conf` sur le serveur :
   ```ini
   [onedrive]
   type = onedrive
   token = {"access_token":"...","token_type":"...","refresh_token":"...","expiry":"..."}
   drive_id = ...
   drive_type = personal
   ```

### Commandes essentielles

```bash
# Lister
rclone ls onedrive:
rclone tree onedrive: --limit 5

# Créer dossier
rclone mkdir onedrive:Projets/CAO

# Déplacer (move = copy + delete source)
rclone move onedrive:AncienDossier onedrive:NouveauDossier/

# Copier
rclone copy onedrive:Source onedrive:Dest/

# Supprimer
rclone rmdir onedrive:DossierVide           # dossier vide
rclone purge onedrive:DossierASupprimer     # dossier + contenu
rclone delete onedrive:fichier.txt          # un fichier

# Taille d'un dossier
rclone size onedrive:backups\ appareils/
```

## ⚠️ Piège : JSON output stocké dans un fichier

Quand le résultat d'une commande est volumineux, Composio écrit la sortie dans un fichier :

```json
{
  "successful": true,
  "storedInFile": true,
  "outputFilePath": "/tmp/composio/adhoc_XXXX/ONE_DRIVE_ONEDRIVE_FIND_FOLDER_OUTPUT_XXXX.json"
}
```

**Le stdout ne contient que les métadonnées, PAS les données réelles.**
Pour lire les données :

```python
import json
with open(outputFilePath) as f:
    data = json.load(f)
    items = data.get("data", {}).get("value", [])
```

**En bash :**
```bash
# Extraire le outputFilePath du JSON initial
OUTPUT_FILE=$(composio execute "ONE_DRIVE_ONEDRIVE_FIND_FOLDER" -d '{"folder":"/"}' 2>/dev/null | grep -oP '"outputFilePath"\s*:\s*"\K[^"]+')
cat "$OUTPUT_FILE" | jq '.data.value[] | {name: .name, size: .size}'
```

## Inventaire OneDrive

### Lister la racine

```bash
composio execute "ONE_DRIVE_ONEDRIVE_FIND_FOLDER" -d '{"folder":"/"}'
```

### Lire depuis le fichier de sortie

```python
import subprocess, json, os, sys

def list_folder(folder="/"):
    payload = json.dumps({"folder": folder})
    cmd = f"composio execute \"ONE_DRIVE_ONEDRIVE_FIND_FOLDER\" -d '{payload}'"
    r = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=60)
    
    for line in r.stdout.strip().split("\n"):
        line = line.strip()
        if line.startswith("{"):
            try:
                result = json.loads(line)
                if result.get("storedInFile") and result.get("outputFilePath"):
                    fp = result["outputFilePath"]
                    if os.path.exists(fp):
                        with open(fp) as f:
                            return json.load(f).get("data", {}).get("value", [])
                return result.get("data", {}).get("value", [])
            except:
                continue
    return []
```

### Formater la taille

```python
def human_size(size):
    if size > 10**9: return f"{size/10**9:.1f} Go"
    if size > 10**6: return f"{size/10**6:.0f} Mo"
    if size > 10**3: return f"{size/10**3:.0f} Ko"
    return f"{size} o"
```

## Réorganisation OneDrive — Approche

Composio ne permettant ni move ni delete, utiliser **rclone** (le plus efficace et durable) :

### Option A : API Graph directe
Nécessite d'obtenir un token OAuth Microsoft Graph (via browser flow) puis :
```bash
# Move via Microsoft Graph API
curl -X PATCH "https://graph.microsoft.com/v1.0/me/drive/items/{item-id}" \
  -H "Authorization: Bearer {token}" \
  -H "Content-Type: application/json" \
  -d '{"parentReference": {"id": "new-folder-id"}, "name": "new-name"}'

# Delete
curl -X DELETE "https://graph.microsoft.com/v1.0/me/drive/items/{item-id}" \
  -H "Authorization: Bearer {token}"
```

### Option B : Guide manuel via onedrive.live.com
L'utilisateur fait les drag-and-drop dans l'interface web.

## Analyse de stockage

Structure typique trouvée (compte User, **~214 Go utilisés**) :

| Dossier | Taille | Contenu |
|---|---|---|
| backups appareils | ~68 Go | Backups iPhone/iPad (2015-2023) |
| Images | ~93 Go | Photos (dont backup HDD papy ~78 Go) |
| Bureau | ~21 Go | Sync desktop |
| Documents | ~9 Go | Fourre-tout depuis 2015 |
| Games | ~12 Go | Installeurs |
| Projets CAO | ~280 Mo | SolidWorks, Inventor, KICad, découpe jet d'eau |
| Scolaire | ~4 Go | Archives cours |

> **Plan de réorganisation :** voir [`references/onedrive-storage-plan.md`](references/onedrive-storage-plan.md) pour la structure cible recommandée, les gros consommateurs à traiter, et le workflow de réorganisation via Composio.

## Référence : Connexion par lien OAuth

Pour les apps qui ne renvoient pas d'URL directe avec `--no-wait` :

```bash
# Essayer le link normal avec un timeout pour éviter le blocage
timeout 10 composio link one_drive 2>&1 || true

# Puis avec --no-wait
composio link one_drive --no-wait
```

Certaines apps (onedrive, microsoft) peuvent ne pas répondre immédiatement.
Si `--no-wait` ne renvoie que `"status": "pending"` sans `redirect_url`, attendre quelques secondes et réessayer car le lien est déjà en cours d'initialisation côté backend.
