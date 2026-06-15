# Composio Setup — Intégration Outlook dans Hermes

## Installation

```bash
curl -fsSL https://composio.dev/install | bash
# Ajouter ~/.composio au PATH
export PATH="$HOME/.composio:$PATH"
```

**Prérequis :** `unzip` (installer avec `sudo apt-get install -y unzip`)

## Authentification

Le `composio login` standard attend le polling navigateur mais timeout en non-interactif.

**Procédure fiable :**

```bash
# Étape 1 : Obtenir le lien d'auth
composio login --no-wait
# → renvoie un JSON avec "login_url" et "cli_key"

# Étape 2 : Ouvrir le lien dans un navigateur
# Aller sur https://dashboard.composio.dev/?cliKey=XXXXXXXX

# Étape 3 : Finaliser la connexion
composio login --key <CLI_KEY_RECU>
```

**⚠️ Piège :** Le CLI key expire en ~2 minutes. Si `--key` est trop tardif, regénérer
avec `composio login --no-wait`.

## Connexion Outlook

```bash
# Lister les comptes existants
composio link outlook --list

# Nouveau compte (avec alias pour distinguer)
composio link outlook --no-wait --alias henallux
# → renvoie redirect_url → ouvrir dans navigateur → autoriser OAuth

# Vérifier le statut
composio link outlook --list
# → "status": "ACTIVE" = OK
```

### ⚠️ Piège alias technique Outlook

Quand `composio link outlook` est fait avec l'UPN principal (ex: `student@university.be`),
Microsoft peut connecter un **alias technique** comme `outlook_YOUR_DRIVE_ID@outlook.com`
au lieu du vrai compte. Résultat : l'API Graph montre une boîte quasi vide (0-3 emails)
alors que la vraie boîte en a des centaines.

**Solution :** Supprimer le connected account (via app.composio.dev) et relinker avec
`--alias` avant la création. Le nouvel alias force un nouveau consent OAuth où Microsoft
montre le vrai compte plutôt que l'alias.

### Compte scolaire (tenant bloqué)

Les tenants Office 365 Education (comme Hénallux : `YOUR_TENANT_ID`)
bloquent par défaut les apps tierces. L'utilisateur doit :
1. Faire la demande d'accès (l'admin reçoit une notification)
2. L'admin approuve dans le portail Azure AD → Applications d'entreprise → Composio
3. L'utilisateur reçoit un email de confirmation
4. Relancer `composio link outlook --alias henallux`

### ⚠️ Multi-comptes : comment cibler le bon

Quand plusieurs connected accounts existent pour outlook, l'utilisateur Antoine a deux
comptes ACTIVE (id: YOUR_CONNECTION_ID — alias None, et ca_igJu3pZ7nB7d — alias "henallux").
Le second (alias "henallux") est le bon avec 1199 emails. Le MCP utilise par défaut
le plus récent, mais `composio execute` utilise le premier. En cas de doute :
```bash
composio link outlook --list  # identifier les deux
```
Puis spécifier l'alias dans les appels ou utiliser les outils MCP qui pointent
automatiquement vers le bon.

## Configuration MCP

Ajouter dans `~/.hermes/config.yaml` :

```yaml
mcp_servers:
  composio_outlook:
    url: "https://connect.composio.dev/mcp"
    headers:
      x-consumer-api-key: "VOTRE_API_KEY"
    connect_timeout: 60
    timeout: 180
```

**Où trouver l'API key :** `~/.composio/user_data.json` contient `{"api_key": "uak_..."}`.

## Outils Outlook disponibles via MCP

Les outils apparaissent avec le préfixe `mcp_composio_outlook_*` :

### Disponibles (Consumer plan)
- `OUTLOOK_QUERY_EMAILS` — Lire/filtrer les emails (top, folder, filter, select, orderby)
- `OUTLOOK_LIST_MAIL_FOLDERS` — Lister les dossiers
- `OUTLOOK_SEARCH_MESSAGES` — Rechercher dans la boîte
- `OUTLOOK_GET_MESSAGE` — Lire un email spécifique
- `OUTLOOK_LIST_CALENDARS` — Lister les calendriers
- `OUTLOOK_LIST_EVENTS` — Lister les événements d'un calendrier
- `OUTLOOK_SEND_EMAIL` — Envoyer un email
- `OUTLOOK_CREATE_DRAFT` — Créer un brouillon

### NON disponibles (Consumer plan)
**Aucun outil de suppression/déplacement :**
- ❌ `OUTLOOK_DELETE_EMAIL` / `OUTLOOK_MOVE_TO_TRASH` — pas dans le toolkit Consumer
- ❌ `OUTLOOK_PERMANENT_DELETE_MESSAGE` — pas dans le toolkit Consumer
- ❌ `OUTLOOK_MOVE_EMAIL` — pas dans le toolkit Consumer
- ❌ `OUTLOOK_UPDATE_MESSAGE` (marquer lu/non-lu) — pas dans le toolkit Consumer

**Conséquence :** Le nettoyage des emails Outlook doit se faire manuellement depuis
l'interface Outlook, ou via l'API Graph directement (hors champ actuel du MCP).
Ne pas essayer d'utiliser composio pour supprimer des emails Outlook.

### Teams et OneDrive
Les toolkits `microsoft-teams` et `onedrive` existent dans le catalogue Composio
mais ne sont **pas disponibles en Consumer plan**. `composio link <slug>` échoue
silencieusement (aucun résultat, pas d'erreur). Nécessite un projet Developer.

### Résultat dans un fichier
Pour les grosses requêtes (200+ emails), Composio stocke le résultat dans un fichier
temporaire au lieu de le renvoyer inline.
Vérifier `data.get("storedInFile")` — si vrai, lire `data["outputFilePath"]`.

## Dépannage

| Problème | Cause | Solution |
|---|---|---|
| `composio` not found | Pas dans le PATH | `export PATH="$HOME/.composio:$PATH"` |
| `composio login` timeout | Pas de polling en non-interactif | Utiliser `--no-wait` + `--key` |
| Boîte Outlook vide (3 emails) | Mauvais alias connecté | Supprimer et relinker avec `--alias` |
| "Admin must approve" | Tenant bloque apps tierces | Attendre approbation admin |
| Résultat non trouvé dans data.value | Stocké dans un fichier | Vérifier `storedInFile` → lire `outputFilePath` |
| `Update available` pollue le JSON | Composio stdout | Chercher le JSON avec `re.search(r'\{.*\}', stdout, re.DOTALL)` |
| `composio execute` utilise le mauvais compte | Multi-comptes | Vérifier avec `composio link outlook --list` |
