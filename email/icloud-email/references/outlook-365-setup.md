# Outlook / Office 365 — Procédure de connexion

Deux types de comptes Microsoft possibles :

| Type | `project_type` Composio | Exemple |
|------|------------------------|---------|
| **Personnel** (Microsoft Account) | `CONSUMER` | user@example.com |
| **Scolaire / Professionnel** (Entra ID) | `ORGANIZATIONAL` | student@university.be |

---

## Compte Microsoft Personnel (CONSUMER)

**Compte :** `user@example.com`
**Mot de passe :** `MacBookPro` (stocké dans pass, pas de clé dédiée)

### Connexion Composio

1. **Nettoyer les anciennes connexions Outlook expirées** (piège — voir ci-dessous) :
   ```bash
   export PATH="$HOME/.composio:$PATH"
   composio connections list  # repérer les word_id des connexions EXPIRED
   ```

2. **Générer le lien OAuth :**
   ```bash
   composio link outlook --no-wait
   ```
   → Retourne un `redirect_url` vers `https://connect.composio.dev/link/lk_XXXXXX` avec `project_type: CONSUMER`

3. **Ouvrir l'URL** dans le navigateur, se connecter avec l'email et mot de passe Microsoft, autoriser Composio.

4. **Vérifier la connexion :**
   ```bash
   composio connections list  # outlook doit apparaître en "ACTIVE"
   composio execute "OUTLOOK_LIST_MAIL_FOLDERS" -d '{"user_id":"me"}'
   ```

### ⚠️ Piège : `composio connections remove` ne supprime pas les connexions EXPIRED

Les connexions expirées (`status: EXPIRED`) restent dans la liste même après `composio connections remove <word_id>` (la commande retourne exit 0 mais ne fait rien). **Ce n'est pas bloquant** — on peut lier une nouvelle connexion Outlook sans supprimer les anciennes. Simplement ignorer les EXPIRED.

---

## Compte Scolaire Office 365 — Hénallux (ORGANIZATIONAL)

**Compte :** `student@university.be`
**Tenant ID :** `YOUR_TENANT_ID`

## Problème

Les comptes scolaires Office 365 imposent **MFA** (multi-factor authentication).
Le mot de passe simple échoue en IMAP/SMTP avec :
`535 5.7.139 Authentication unsuccessful, the request did not meet the criteria`

## Solutions testées

### ❌ OAuth2 Device Code Flow (via msal)
- A fonctionné avec le tenant Hénallux
- Le device code est bien reçu (`login.microsoft.com/device`)
- Mais le token n'est jamais délivré après autorisation — le polling expire
- **Non viable pour l'instant**

### ✅ Composio Connect (recommandé)
Composio gère OAuth2 automatiquement. Procédure :

1. **Installer le CLI** :
   ```bash
   curl -fsSL https://composio.dev/install | bash
   # Prérequis : unzip
   ```

2. **Authentification non-interactive** (piège : `composio login` timeout par défaut) :
   ```bash
   # Étape 1 : Obtenir l'URL de login (timeout pour ne pas bloquer)
   export PATH="$HOME/.composio:$PATH"
   timeout 5 composio login 2>&1 || true

   # Étape 2 : Ouvrir l'URL affichée dans le navigateur
   # https://dashboard.composio.dev/?cliKey=XXXXXX

   # Étape 3 : Finaliser avec la clé
   composio login --key XXXXXX
   ```

3. **Connecter Outlook** :
   ```bash
   # Étape 1 : Obtenir l'URL d'autorisation OAuth
   timeout 5 composio link outlook --no-wait 2>&1

   # Étape 2 : Ouvrir l'URL redirect_url dans le navigateur
   # https://connect.composio.dev/link/lk_XXXXXX

   # Étape 3 : Se connecter avec student@university.be
   # Étape 4 : Autoriser Composio
   ```

4. **Compte connecté** :
   - Email Composio : `user@gmail.com`
   - Org : `sacre2502_workspace` (`ok_2aLBGoq1t351`)

5. **Outils disponibles après connexion** :
   - `OUTLOOK_LIST_MAIL_FOLDERS`
   - `OUTLOOK_QUERY_EMAILS`
   - `OUTLOOK_GET_MESSAGE`
   - `OUTLOOK_SEARCH_MESSAGES`
   - `OUTLOOK_LIST_CALENDARS`
   - `OUTLOOK_LIST_EVENTS`

### ✅ App Password (alternative simple)
1. Aller sur https://aka.ms/MySecurityInfo
2. "Ajouter une méthode de connexion" → "Mot de passe d'application"
3. Utiliser les 16 caractères comme mot de passe IMAP/SMTP standard
4. Serveurs : `outlook.office365.com` (IMAP 993 TLS, SMTP 587 STARTTLS)

## Config Himalaya

Une fois qu'un App Password est généré, ajouter dans `~/.config/himalaya/config.toml` :

```toml
[accounts.henallux]
email = "student@university.be"
display-name = "User (Hénallux)"
default = false

backend.type = "imap"
backend.host = "outlook.office365.com"
backend.port = 993
backend.encryption.type = "tls"
backend.login = "student@university.be"
backend.auth.type = "password"
backend.auth.cmd = "pass show email/henallux"

message.send.backend.type = "smtp"
message.send.backend.host = "smtp.office365.com"
message.send.backend.port = 587
message.send.backend.encryption.type = "start-tls"
message.send.backend.login = "student@university.be"
message.send.backend.auth.type = "password"
message.send.backend.auth.cmd = "pass show email/henallux"

folder.aliases.inbox = "INBOX"
folder.aliases.sent = "Sent Items"
folder.aliases.drafts = "Drafts"
folder.aliases.trash = "Deleted Items"
folder.aliases.archive = "Archive"
folder.aliases.junk = "Junk Email"
```

---

## OneDrive (Microsoft Personnel) — Connexion Composio

Le même compte Microsoft personnel (`user@example.com`) peut aussi donner accès à OneDrive via Composio.

### Connexion

```bash
export PATH="$HOME/.composio:$PATH"

# Étape 1 : Générer l'URL OAuth
composio link one_drive --no-wait
# → Retourne redirect_url vers https://connect.composio.dev/link/lk_XXXXXX

# Étape 2 : Ouvrir l'URL dans le navigateur, autoriser
# Étape 3 : Vérifier
composio connections list  # one_drive doit être "ACTIVE"
```

### Outils disponibles

| Slug | Description |
|------|-------------|
| `ONE_DRIVE_ONEDRIVE_UPLOAD_FILE` | Uploader un fichier |
| `ONE_DRIVE_ONEDRIVE_CREATE_TEXT_FILE` | Créer un fichier texte |
| `ONE_DRIVE_ONEDRIVE_FIND_FOLDER` | Trouver dossiers/fichiers |
| `ONE_DRIVE_ONEDRIVE_CREATE_FOLDER` | Créer un dossier |
| `ONE_DRIVE_CREATE_LINK` | Générer un lien de partage |
| `ONE_DRIVE_GET_FOLLOWED_ITEM` | Items suivis |
| `ONE_DRIVE_FOLLOW_ITEM` | Suivre un item |

### ⚠️ Pièges d'usage

- **Paramètre `folder` pas `folder_path`** : `ONE_DRIVE_ONEDRIVE_FIND_FOLDER` utilise `"folder":"/"` (string), pas `folder_path`.
- **Paramètre `expand` attend un string** : `"expand": "children"`, pas un booléen.
- **Gros volumes de sortie** : Quand le résultat est volumineux, Composio retourne `"storedInFile": true` avec un `outputFilePath`. Lire le fichier directement :
  ```bash
  cat /tmp/composio/adhoc_*/ONE_DRIVE_*_OUTPUT_*.json | python3 -m json.tool | head -50
  ```
- **`--no-wait` est nécessaire** : Sans ce flag, `composio link one_drive` timeout silencieusement sans retourner l'URL.

### Test rapide

```bash
composio execute "ONE_DRIVE_ONEDRIVE_FIND_FOLDER" -d '{"folder":"/"}'
```

---

## Commandes avec Composio depuis Hermes

```bash
export PATH="$HOME/.composio:$PATH"

# Lister les dossiers
composio execute "OUTLOOK_LIST_MAIL_FOLDERS" -d '{"user_id":"me"}'

# Lire les emails récents
composio execute "OUTLOOK_QUERY_EMAILS" -d '{"top":10,"folder":"inbox","orderby":"receivedDateTime desc","user_id":"me"}'

# Chercher des emails
composio execute "OUTLOOK_SEARCH_MESSAGES" -d '{"search":"facture","user_id":"me"}'
```
