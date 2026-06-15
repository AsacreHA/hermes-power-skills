---
name: icloud-email
description: "Gestion des emails d'User : iCloud (Himalaya CLI + CalDAV) et Outlook Hénallux (Composio MCP), calendriers, rappels, automatisation cron, nettoyage, intégration MCP"
version: 1.6.0
author: antoine
metadata:
  hermes:
    tags: [icloud, email, himalaya, imap, smtp, caldav, reminders, calendar, outlook, composio, mcp]
prerequisites:
  commands: [himalaya]
  passes:
    - email/icloud
  python_packages: [caldav, icalendar]
  config_files:
    - ~/.config/himalaya/config.toml
---

# iCloud Email — Gestion complète

## Contexte

User gère **deux comptes email** via Hermes :

### 1. iCloud (principal)
- **Adresse :** user@example.com
- **Client :** Himalaya CLI (IMAP/SMTP)
- **Mot de passe :** Spécifique à l'application, stocké dans `pass` (email/icloud)
- **Calendriers :** CalDAV (caldav.icloud.com) — 5 calendriers (Rappels ⚠️, Personnel, Travail, Calendrier, Family)
- **Compte par défaut Himalaya :** `icloud`

### 2. Outlook Hénallux (école)
- **Adresse :** student@university.be
- **Client :** Composio MCP (Microsoft Graph API via OAuth2)
- **Auth :** OAuth2 (approuvé par admin IT, YOUR_CONNECTION_ID, ACTIF)
- **Perms :** Mail.ReadWrite, Mail.Send, Calendars.ReadWrite, Contacts.ReadWrite
- **MCP préfixe :** `mcp_composio_outlook_*`
- **Tenant :** `YOUR_TENANT_ID` (Hénallux)

**⚠️ IMPORTANT :** Pour les actions email :
- iCloud → utiliser `himalaya` + le skill
- Outlook Hénallux → utiliser `composio execute "OUTLOOK_*"` ou les outils MCP (`mcp_composio_outlook_*`)
- Pour les rappels → TOUJOURS utiliser iCloud CalDAV (les rappels Outlook ne sont pas configurés)

**Style de communication :** Antoine est concis, direct, écrit en français. Ne pas sur-expliquer. Livrer les résultats sans blabla. Il utilise des ordres directs ("supprime", "crée", "liste"). Exécuter immédiatement sans demander confirmation pour des actions déjà demandées.

**Style emails pro (travail, employeur) :** Ni guindé ni trop familier — direct et détendu. Ton de la personne qui écrit détermine le registre : si l'expéditeur signe par son prénom et écrit de façon naturelle, répondre sur le même ton. Pas de formules ampoulées.

**⚠️ Toujours brouillon d'abord :** Pour TOUT email sortant (nouveau ou réponse), ne JAMAIS envoyer directement. Présenter d'abord le brouillon à Antoine, puis utiliser `clarify()` en question OUVERTE (pas de QCM) pour qu'il puisse corriger/approuver/réécrire librement. Format texte normal, pas de bloc code.

## Pièges & Prérequis

1. **Skills Apple du Skills Hub (apple-notes, apple-reminders, findmy, imessage, macos-computer-use) sont macOS-only — NE PAS INSTALLER sur Linux.**
   Ces skills nécessitent des binaires natifs macOS (`memo`, `remindctl`, etc.) qui n'existent pas sur Linux.
   Notre stack CalDAV + Himalaya couvre déjà tout l'écosystème iCloud (emails, calendriers, rappels) sur Linux.

2. **Mot de passe spécifique à l'application** — Le mot de passe iCloud normal ne marche pas.
   Généré sur https://appleid.apple.com/account/manage → "Mots de passe spécifiques à l'application"
2. **Dossiers iCloud** — Noms non-standards : `Sent Messages`, `Deleted Messages`, `Junk`
   (déjà mappés dans la config via `folder.aliases`)
3. **Warnings IMAP** — Les `WARN imap_codec::response: Rectified missing text` sont normaux pour iCloud
4. **Toujours utiliser `--account icloud`** si jamais tu ajoutes un autre compte, mais icloud est le `default = true`
5. **Output JSON** — Utiliser `--output json` pour les opérations programmatiques (suivi par `jq` ou Python)
6. **Recherche `from:expéditeur` NE FONCTIONNE PAS avec iCloud** — Himalaya + iCloud ignore la
   syntaxe `from:nom`. Toujours utiliser la recherche textuelle avec `grep` sur la sortie de `himalaya envelope list`.
7. **Pagination iCloud instable** — iCloud renvoie des résultats différents à chaque page quand on
   supprime des emails. Les IDs peuvent changer entre deux listages. Toujours faire une boucle :
   lister → supprimer → relister → supprimer jusqu'à ne plus rien trouver.
8. **⚠️ Suppression manuelle peu fiable pour le massif** — La suppression manuelle par lots de 10
   (`himalaya message delete ID1 ID2 ... ID10`) fonctionne mais iCloud renumérote les IDs entre les
   passes et des emails réapparaissent. Pour plus de 20 emails à supprimer, **toujours préférer le
   script cleanup** qui boucle automatiquement jusqu'à épuisement.
9. **Script cleanup prêt** — Utiliser `python3 ~/.hermes/skills/email/icloud-email/scripts/cleanup-icloud.py`
   pour tout nettoyage massif. Ne PAS faire manuellement lot par lot au-delà de 20 IDs.

10. **Messages anciens → corps vides** — iCloud IMAP ne retourne pas le contenu des messages
    très anciens (2+ ans) via `himalaya message read`. Le sujet et les headers sont visibles
    dans le listing, mais le corps est vide. Inutile d'insister avec `export` ou IMAP direct.
    Si Antoine veut consulter son style d'écriture passé, chercher des emails récents
    (< 6 mois) ou s'appuyer sur les conventions du skill.

11. **⚠️ Envoi par heredoc (`cat << 'EOF' … EOF`) peut échouer** — Le terminal tool détecte `&` dans les URLs ou
    caractères spéciaux et bloque la commande. **Fallback :** écrire le corps dans un fichier temporaire
    avec `write_file`, puis envoyer avec `echo` :
    ```bash
    echo "From: user@example.com
    To: destinataire@example.com
    Subject: Sujet

    $(cat /tmp/email.txt)" | himalaya template send
    ```
    Cette méthode est plus fiable pour les emails longs ou contenant des URLs/liens.

12. **⚠️ `himalaya message delete` depuis la corbeille = move vers INBOX, PAS suppression définitive.**
    Quand on fait `himalaya message delete <ID>` sur des emails déjà dans "Deleted Messages",
    himalaya répond "Message(s) successfully removed from INBOX!" et les emails réapparaissent
    dans la corbeille — ils ne sont PAS supprimés définitivement. C'est un bug himalaya avec iCloud.
    Pour vider la corbeille, utiliser OBLIGATOIREMENT le script `scripts/empty-trash.py` qui
    passe par IMAP direct Python (STORE +FLAGS \Deleted puis EXPUNGE).
   pour un nettoyage massif itératif. Éditer `SENDER_PATTERNS` dans le script avant de lancer.
   Voir `references/blacklisted-senders.md` pour la blacklist complète.

## ⚠️ CRÉATION DE RAPPELS — DÉCLENCHEMENT AUTOMATIQUE

**IMPORTANT :** Quand l'utilisateur demande de créer un rappel/reminder, l'agent doit :
1. Charger ce skill
2. **EXÉCUTER IMMÉDIATEMENT** le script `scripts/create-reminder.py` — ne pas juste documenter
3. Ne JAMAIS demander confirmation pour une création de rappel

**Script de création de rappels :**
```bash
python3 ~/.hermes/skills/email/icloud-email/scripts/create-reminder.py "Titre du rappel"

# Avec échéance et priorité :
python3 ~/.hermes/skills/email/icloud-email/scripts/create-reminder.py "Acheter pain" --due "2026-05-30 18:00" --priority 1 --notes "Boulangerie du coin"
```

Le script gère :
- `--due YYYY-MM-DD` ou `--due "YYYY-MM-DD HH:MM"`
- `--priority 1-9` (1=élevée, 5=moyenne, 9=faible)
- `--notes "texte"`
- `--list "Nom de liste"` (défaut: Rappels)

## Opérations

### 1. Lister les emails

**INBOX (10 derniers):**
```bash
himalaya envelope list --page 1 --page-size 10
```

**Boîte d'envoi (Sent Messages):**
```bash
himalaya envelope list --folder "Sent Messages" --page 1 --page-size 10
```

**Dossiers disponibles:**
```bash
himalaya folder list
```

### 2. Lire un email

```bash
himalaya message read <ID>
```

Avec export raw MIME pour voir toutes les infos:
```bash
himalaya message export <ID> --full | head -100
```

### 3. Chercher des emails

⚠️ `from:nom` NE MARCHE PAS avec iCloud — Himalaya + iCloud ignorent la syntaxe.
`subject:`, `since:`, `before:` fonctionnent avec iCloud MAIS la méthode la plus fiable
pour TOUTE recherche est `himalaya envelope list` + `grep` :

```bash
himalaya envelope list --page 1 --page-size 2000 2>/dev/null | grep -i "apple"
```

**Par mot-clé dans le sujet:** (fonctionne avec iCloud)
```bash
himalaya envelope list subject:"mot-clé"
```

**Par date:** (fonctionne avec iCloud)
```bash
himalaya envelope list since:2026-05-01 before:2026-05-28
```

**Recherche combinée (via grep):**
```bash
himalaya envelope list --page 1 --page-size 2000 2>/dev/null | grep -iE "paypal|recu"
```

### 4. Envoyer un email

⚠️ **Ne jamais envoyer directement.** Toujours présenter le brouillon à Antoine d'abord
avec `clarify()` en question ouverte.

**Simple texte (méthode heredoc — pour emails courts sans URLs):**
```bash
cat << 'EOF' | himalaya template send
From: user@example.com
To: destinataire@example.com
Subject: Sujet du message

Bonjour,

Ceci est un message envoyé depuis Hermes.

Cordialement,
Antoine
EOF
```

**⚠️ Méthode fallback (recommandée pour emails longs ou avec URLs/liens) :**
Le heredoc échoue quand le corps contient des `&` (ex: `https://...?param=valeur&autre=...`).
Écrire le corps dans un fichier temporaire avec `write_file`, puis :
```bash
echo "From: user@example.com
To: destinataire@example.com
Subject: Sujet

$(cat /tmp/email.txt)" | himalaya template send
```

**Avec CC:**
```bash
cat << 'EOF' | himalaya template send
From: user@example.com
To: principal@example.com
Cc: copie@example.com
Subject: Sujet

Message ici.
EOF
```

**Avec pièce jointe:**
```bash
cat << 'EOF' | himalaya template send
From: user@example.com
To: destinataire@example.com
Subject: Document joint

Veuillez trouver le document ci-joint.

<#part filename=/chemin/vers/fichier.pdf name=document.pdf><#/part>
EOF
```

### 5. Répondre à un email

⚠️ **Ne jamais envoyer directement.** Toujours lire l'email, préparer un brouillon en s'inspirant
du style des emails passés d'Antoine dans le même contexte, puis présenter à Antoine
avec `clarify()` en question ouverte.

**Réponse simple (template, puis éditer et envoyer):**
```bash
himalaya template reply <ID> | sed 's/^$/\
Bonjour,\
\
Voici ma réponse.\
\
Antoine/' | himalaya template send
```

**Réponse à tous:**
```bash
himalaya template reply <ID> --all | sed 's/^$/\
.../' | himalaya template send
```

### 6. Transférer un email

```bash
himalaya template forward <ID> | sed 's/^To:.*/To: nouveau@destinataire.com/' | himalaya template send
```

### 7. Gérer les pièces jointes

**Télécharger les pièces jointes d'un message:**
```bash
# ⚠️ himalaya v1+ n'accepte PAS --dir. Les fichiers vont dans ~/Downloads/ par défaut.
himalaya attachment download <ID>
```

**Télécharger les pièces jointes de plusieurs messages d'un coup:**
```bash
for id in 32549 32550 32551; do
    himalaya attachment download "$id" 2>&1 | grep -v "WARN"
done
# Les PDFs seront dans ~/Downloads/scan_*.pdf
```

**Note :** Le flag `--dir` documenté dans d'anciennes versions n'existe plus. Les pièces jointes atterrissent toujours dans `~/Downloads/`. Pour les déplacer ensuite : `mv ~/Downloads/scan_*.pdf /tmp/dossier/`.

### 8. Déplacer / Copier des emails

**Déplacer vers Archive:**
```bash
himalaya message move <ID> "Archive"
```

**Déplacer vers un dossier:**
```bash
himalaya message move <ID> "Junk"
```

**Copier:**
```bash
himalaya message copy <ID> "Archive"
```

### 9. Supprimer des emails

**Suppression simple:**
```bash
himalaya message delete <ID>
```

**Suppression multiple (lots de 10 max):**
```bash
himalaya message delete 32366 32348 32322
```

**Nettoyage massif — supprimer TOUS les emails de N expéditeurs de l'INBOX:**
⚠️ iCloud a un cache de pagination qui fait réapparaître des emails après suppression.
Toujours faire plusieurs passes jusqu'à ne plus rien trouver.

Utiliser le script `scripts/cleanup-icloud.py` pour une suppression fiable en boucle :
```bash
python3 ~/.hermes/skills/email/icloud-email/scripts/cleanup-icloud.py
```
Éditer `SENDER_PATTERNS` dans le script avant de lancer (ou copier les patterns depuis
`references/blacklisted-senders.md`).

### 10. Gérer les flags (lu/non-lu, etc.)

**Marquer comme lu:**
```bash
himalaya flag add <ID> seen
```

**Marquer comme non-lu:**
```bash
himalaya flag remove <ID> seen
```

**PIÈGE — syntaxe `--flag` invalide :** Himalaya (v1+) n'accepte PAS l'option `--flag`. Le nom du flag (`seen`, `flagged`, `answered`, `deleted`, `draft`) est un argument positionnel passé après l'ID. Ne pas utiliser `--flag seen`, juste `seen`.

### 11. Calendriers — Accès CalDAV iCloud

Le même mot de passe spécifique à l'application (pass `email/icloud`) donne accès
aux calendriers et rappels iCloud via **CalDAV**.

**URL CalDAV :** `https://caldav.icloud.com/`

**Calendriers détectés :**
- `Rappels ⚠️` — Les rappels iCloud (VTODO)
- `Personnel` (id: home)
- `Travail` (id: work)
- `Calendrier` (id: z-2020...)
- `Family`

**Connexion Python :**
```python
import caldav, subprocess

pwd = subprocess.run(["pass", "show", "email/icloud"], capture_output=True, text=True).stdout.strip()
client = caldav.DAVClient(
    url="https://caldav.icloud.com/",
    username="user@example.com",
    password=pwd
)
principal = client.principal()
calendars = principal.calendars()
```

**Créer un rappel (VTODO) dans iCloud Reminders :**
```python
import caldav, uuid, subprocess
from datetime import datetime
from icalendar import Calendar, Todo

pwd = subprocess.run(["pass", "show", "email/icloud"], capture_output=True, text=True).stdout.strip()
client = caldav.DAVClient(url="https://caldav.icloud.com/", username="user@example.com", password=pwd)
principal = client.principal()
target = [c for c in principal.calendars() if "Rappels" in str(c)][0]

cal = Calendar()
cal.add('prodid', '-//Hermes//email2reminder//FR')
cal.add('version', '2.0')
todo = Todo()
todo.add('uid', str(uuid.uuid4()))
todo.add('summary', "Titre du rappel")
todo.add('description', "Détails optionnels")
todo.add('dtstamp', datetime.now())
cal.add_component(todo)
target.save_event(cal.to_ical().decode())
```

**Notes :**
- Les rappels iCloud sont stockés comme des `VTODO` et sauvegardés via `save_event()`
- `get_properties()` peut planter avec `AttributeError: 'str' object has no attribute 'xmlelement'`
  (bug connu de la lib caldav 3.x) → contournement : se contenter de `str(cal)` et `cal.url`
- La lib `caldav` et `icalendar` sont nécessaires : `pip3 install caldav icalendar`
- Voir `references/caldav-howto.md` pour plus de détails\n- Voir `references/composio-setup.md` pour la procédure de connexion Outlook/Office 365 via Composio

## Automatisation Cron

### Daily Email → Rappels (3x/jour : 9h, 13h, 17h)

Un cronjob est actif : `c45f0abba90b` — 3 fois par jour (9h, 13h, 17h).
⚠️ **Pourquoi 3x/jour :** Le cron à 9h seulement rate les mails arrivés l'après-midi (ex: mails pro des collègues Colruyt qui arrivent vers 10h-14h). Les 3 passages couvrent matin, début d'après-midi et fin d'après-midi. Si Antoine se plaint encore de mails ratés, ajouter un passage à 20h.

**Ce qu'il fait :**
1. Liste les emails reçus aujourd'hui dans l'INBOX iCloud
2. Pour chaque email, lit le corps et analyse le contenu
3. Crée des rappels dans iCloud Reminders (calendrier "Rappels ⚠️") pour :
   - Factures à payer
   - Livraisons / commandes à suivre
   - Échéances et deadlines
   - RDV et confirmations
   - Actions en attente
4. Ignore : newsletters, marketing, notifications de sécurité, spam

**Modifier / désactiver :**
```bash
# Lister tous les cronjobs
hermes cron list

# Mettre en pause
hermes cron pause c45f0abba90b

# Supprimer
hermes cron remove c45f0abba90b
```

### Connexion Outlook / Office 365

Deux types de comptes :

- **Personnel (CONSUMER)** — Compte Microsoft Account (ex: user@example.com).
  Voir `references/outlook-365-setup.md` → section "Compte Microsoft Personnel".
  Simple OAuth via `composio link outlook --no-wait`, marche sans admin IT.

- **Scolaire (ORGANIZATIONAL)** — Compte Entra ID géré par l'établissement (Hénallux).
  ✅ Débloqué — admin consent Microsoft Graph Command Line Tools approuvé le 12/06/2026.
  Connecté via Composio MCP (Outlook) + Device Code Flow (OneDrive, token `~/.config/onedrive_token_school.json`).

**Piège Composio CLI :** `composio login` timeout dans un terminal non-interactif.
Solution : `timeout 5 composio login 2>&1 || true` pour capturer l'URL du dashboard,
puis ouvrir le lien dans un navigateur pour s'authentifier.

### Nettoyage Massif

Script prêt : `scripts/cleanup-icloud.py`
Blacklist complète : `references/blacklisted-senders.md`

```bash
# Lancer le nettoyage
python3 ~/.hermes/skills/email/icloud-email/scripts/cleanup-icloud.py
```

### Vider tous les non-lus — Workflow complet

Quand Antoine demande de "vider les non-lus" ou "zéro non-lu dans la boîte" :

1. **Toujours commencer par le cleanup script** : `python3 scripts/cleanup-icloud.py` — ça
   supprime toutes les pubs blacklistées en masse et règle déjà 80-90% des non-lus.
2. **Lister les non-lus restants** : `himalaya envelope list --page 1 --page-size 500 | grep '\*'`
3. **Classer les reliquats** : pubs non-blacklistées → supprimer ; notifs utiles (PayPal, alertes
   sécurité, factures) → marquer lu ; mails importants (travail, famille) → marquer lu
4. **Marquer les lus** : `himalaya flag add ID1 ID2 ID3 ... seen` par lots de 10
5. **Vérifier** : `himalaya envelope list --page 1 --page-size 500 | grep -c '\*'` doit être 0

⚠️ **Ordre important** : toujours le cleanup script EN PREMIER, avant de marquer des lus.
Les suppressions de pubs nettoient aussi leurs flags `*` automatiquement.

### Ajouter des expéditeurs à la blacklist

Quand un expéditeur récurrent apparaît (3+ occurrences dans les non-lus), l'ajouter à
`references/blacklisted-senders.md` pour que le prochain cleanup l'attrape automatiquement.
Éditer le fichier puis relancer `scripts/cleanup-icloud.py` pour vérifier.

### 12. Vider la corbeille définitivement

⚠️ `himalaya message delete` ne fonctionne PAS pour la suppression définitive depuis
"Deleted Messages" — voir Piège #11. Utiliser le script dédié :

```bash
python3 ~/.hermes/skills/email/icloud-email/scripts/empty-trash.py
```

Le script :
1. Se connecte en IMAP direct (`imaplib`)
2. Sélectionne "Deleted Messages"
3. Flagge tous les messages `\Deleted` par lots de 100
4. EXPUNGE le dossier
5. Vérifie qu'il reste 0 message

**Fonctionnement technique :**
```python
import imaplib, subprocess
pwd = subprocess.run(["pass", "show", "email/icloud"], capture_output=True, text=True).stdout.strip()
mail = imaplib.IMAP4_SSL("imap.mail.me.com", 993)
mail.login("user@example.com", pwd)
mail.select('"Deleted Messages"')
_, ids = mail.search(None, "ALL")
for i in range(0, len(ids[0].split()), 100):
    batch = b','.join(ids[0].split()[i:i+100])
    mail.store(batch, '+FLAGS', '\\Deleted')
mail.expunge()
mail.logout()
```

### 13. Brouillons

**Sauvegarder un brouillon (via template modifié):**
```bash
cat << 'EOF' | himalaya template save
From: user@example.com
To: destinataire@example.com
Subject: Brouillon

Message en cours d'écriture...
EOF
```

**Lister les brouillons:**
```bash
himalaya envelope list --folder "Drafts"
```

## Comptes supplémentaires

### Microsoft 365 (Outlook + OneDrive)

Le compte Microsoft personnel (user@example.com) est connecté via Composio.

- **Outlook** — Connecté via Composio (ACTIVE). Voir `references/outlook-365-setup.md`.
  ⚠️ **Limitation Consumer :** Composio ne donne PAS d'outils de suppression/déplacement
  (ni delete, ni move_to_trash, ni permanent_delete, ni marquer lu). Le nettoyage doit
  se faire manuellement depuis l'interface Outlook ou via l'API Graph directe.
- **OneDrive** — Via le skill **onedrive** (API Graph). Token OAuth stocké dans `pass onedrive/token`.

⚠️ Composio ne permet PAS de déplacer/supprimer des fichiers OneDrive (outils limités).
Pour la gestion avancée de fichiers, le skill **onedrive** avec l'API Graph est nécessaire.

### Outlook / Office 365 scolaire via Composio MCP

Le compte `student@university.be` (tenant Hénallux `YOUR_TENANT_ID`)
est connecté via **Composio MCP** :

- **Méthode :** Composio Connect (OAuth2 géré) → approuvé par admin IT
- **Compte Composio :** user@gmail.com (org: sacre2502_workspace)
- **Permissions :** Mail.ReadWrite, Mail.Send, Calendars.ReadWrite, Contacts.ReadWrite
- **MCP endpoint :** `https://connect.composio.dev/mcp` (configuré dans config.yaml)

**⚠️ Piège alias Outlook :** Quand `composio link outlook` est fait avec l'UPN principal,
Microsoft peut connecter un **alias technique** (`outlook_...@outlook.com`) au lieu du vrai
compte (`@henallux.be`). L'API Graph montre alors une boîte quasi vide. Solution :
supprimer le connected account et relinker avec l'adresse complète.

**Voir :** `references/composio-setup.md` pour les détails d'installation et dépannage.

## Fichiers de référence

- `references/blacklisted-senders.md` — Blacklist complète des expéditeurs
- `references/caldav-howto.md` — Accès CalDAV détaillé
- `references/outlook-365-setup.md` — Procédure de connexion Outlook/OneDrive (scolaire + personnel Microsoft via Composio)
- `references/composio-setup.md` — Installation Composio, connexion Outlook OAuth, MCP config, pièges, outils disponibles et limitations

- `scripts/cleanup-icloud.py` — Script de nettoyage massif
- `scripts/empty-trash.py` — Vider la corbeille iCloud définitivement (IMAP direct)

## Utilisation dans Hermes (depuis une conversation)

L'utilisateur peut demander naturellement :
- "Lis mes derniers emails"
- "Cherche les emails de Apple"
- "Envoie un email à X avec le sujet Y et le message Z"
- "Réponds à l'email 32382"
- "Transfère l'email 42 à jean@example.com"
- "Télécharge les pièces jointes du message 10"
- "Déplace l'email 5 dans Archive"
- "Supprime l'email 7"
- "Marque l'email 12 comme non lu"

L'agent doit charger ce skill avec `skill_view(name='icloud-email')` quand l'utilisateur
parle de sa boîte iCloud, ses emails, ses calendriers, ses rappels/reminders,
ou demande une action email.

Exemples de requêtes qui déclenchent le chargement :
- "Lis mes derniers emails"
- "Cherche les emails de Apple"
- "Envoie un email à X avec le sujet Y et le message Z"
- "Réponds à l'email 32382"
- "Transfère l'email 42 à jean@example.com"
- "Télécharge les pièces jointes du message 10"
- "Déplace l'email 5 dans Archive"
- "Supprime l'email 7"
- "Marque l'email 12 comme non lu"
- "Montre mes calendriers iCloud"
- "Crée un rappel dans iCloud Reminders" → EXÉCUTER scripts/create-reminder.py
- "Nettoie ma boîte des spams"
