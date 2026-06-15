# Diagnostic multi-comptes Outlook Composio

## Contexte

Antoine a 2 connexions Outlook ACTIVES sur Composio, toutes deux pointant vers un **alias technique** Microsoft (`outlook_XXXX@outlook.com`) avec seulement 3 emails. La vraie boîte Hénallux (student@university.be, 1199 emails, 399 non lus) n'est **pas accessible** via Composio actuellement — les OAuth successifs ont tous atterri sur l'alias.

## Comptes connus

| ID Composio | word_id | Alias | Status | Boîte |
|---|---|---|---|---|
| `YOUR_CONNECTION_ID` | `outlook_sulu-feel` | (aucun) | ACTIVE | Alias technique (3 mails) |
| `ca_igJu3pZ7nB7d` | `outlook_assart-avowed` | henallux | ACTIVE | Alias technique (3 mails) aussi ! |

## Signaux d'alias technique

1. **`@odata.context`** dans la réponse JSON contient `users('outlook_YOUR_DRIVE_ID%40outlook.com')`
2. **totalItemCount=3** pour la Boîte de réception (toujours les mêmes 3 notifications Outlook)
3. **`OUTLOOK_SEARCH_MESSAGES`** erreur : *"does not work with @hotmail.com or @outlook.com personal accounts"*
4. **Format alias** : `outlook_<16ch hex>@outlook.com`
5. **Scope sans `profile openid email`** (alias partiel)

## Pourquoi ça arrive

Le tenant Hénallux (YOUR_TENANT_ID) bloque les apps non-admin-consented. Quand Composio fait le OAuth, Microsoft redirige vers un alias technique Outlook.com au lieu du vrai compte scolaire. Même en choisissant `student@university.be` dans l'écran de connexion, le token obtenu peut pointer vers l'alias.

## Solutions testées et résultat

| Approche | Résultat |
|----------|----------|
| `composio link outlook --no-wait --alias henallux` | ✅ Nouveau compte créé mais aussi sur alias technique |
| Device code avec `04b07795-8ddb-461a-bbee-02f9e1bf7b46` (Azure CLI, scope .default) | ✅ Token obtenu mais pas de scopes Mail.Read |
| Device code avec Azure CLI + `Mail.Read` scope | ❌ AADSTS65002 (first-party app) |
| Browser navigate to outlook.office.com from VPS | ❌ Timeout >60s |
| `user_id` param avec word_id | ❌ ErrorInvalidUser 404 |

## Plan B : accès via session_search()

Les données déjà extraites (emails, commandes, contacts) existent dans les sessions passées :

```python
# Chercher les sessions pertinentes rapidement
session_search(query="henallux outlook 1199 inbox")
session_search(query="rexel commande datasheet henallux")
```

## Plan C : navigateur local Antoine

Si l'utilisateur a besoin d'accéder à ses emails Outlook Hénallux :
1. Lui demander d'ouvrir **outlook.office.com** dans son propre navigateur (Surface/PC)
2. Se connecter avec `student@university.be`
3. Copier/coller les infos pertinentes ici
