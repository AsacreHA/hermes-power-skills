---
name: henallux-portail
description: "Se connecter au portail Hénallux (portail.henallux.be) et interagir avec — planning, cours, notes, documents."
author: Hermes Agent
platforms: [linux]
metadata:
  hermes:
    tags: [henallux, school, portail, belgium]
---

# Portail Hénallux

Se connecter au portail étudiant Hénallux (portail.henallux.be) et naviguer/interagir avec les ressources étudiantes.

## Flux d'authentification

Le portail utilise **Keycloak + SAML** :

1. `GET https://portal.university.be/login` → redirige vers `login.henallux.be` (Keycloak)
2. Extraire l'URL d'action du formulaire Keycloak (`action="https://login.henallux.be/...authenticate..."`)
3. `POST` credentials (`username`, `password`, `rememberMe`, `credentialId`, `login`)
4. Si succès : page avec formulaire SAML auto-post contenant `SAMLResponse`
5. Extraire `SAMLResponse` + `RelayState` du HTML
6. `POST` vers `https://portal.university.be/login-saml` avec ces valeurs
7. Suivre les redirections → atterrir sur le portail (`https://portail.henallux.be`)

## Credentials

Les identifiants sont les mêmes que le compte Microsoft school Hénallux.

Username : `student@university.be`

Mot de passe : stocké dans `pass` sous `email/henallux`.

## Script de connexion

```python
import requests
import re
from urllib.parse import unquote

def henallux_login(session=None):
    """Connect to portail.henallux.be. Returns authenticated session or None."""
    if session is None:
        session = requests.Session()
    session.headers.update({
        'User-Agent': 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
    })

    # Étape 1 : Accéder au portail → redirection Keycloak
    r = session.get('https://portal.university.be/login', timeout=20, allow_redirects=True)

    # Étape 2 : Extraire l'URL d'action du formulaire Keycloak
    action_match = re.search(r'action="(https://login\.henallux\.be[^"]+)"', r.text)
    if not action_match:
        raise Exception("Formulaire Keycloak introuvable")
    action_url = action_match.group(1).replace('&amp;', '&')

    # Étape 3 : POST credentials
    import subprocess
    password = subprocess.run(
        ['pass', 'show', 'email/henallux'],
        capture_output=True, text=True
    ).stdout.strip()

    data = {
        'username': 'student@university.be',
        'password': password,
        'rememberMe': 'on',
        'credentialId': '',
        'login': 'Connexion'
    }
    r = session.post(action_url, data=data, timeout=20, allow_redirects=False)

    # Étape 4 : Extraire SAMLResponse du formulaire auto-post
    saml_response = re.search(r'name="SAMLResponse" value="([^"]+)"', r.text)
    relay_state = re.search(r'name="RelayState" value="([^"]+)"', r.text)

    if not saml_response:
        # Vérifier si erreur d'auth
        if 'id="kc-form-login"' in r.text and 'id="password"' in r.text:
            raise Exception("Échec d'authentification — mot de passe incorrect ?")
        raise Exception("Réponse SAML introuvable après login")

    # Étape 5 : POST SAML vers le portail
    saml_url_match = re.search(r'action="(https://portail\.henallux\.be[^"]+)"', r.text)
    saml_url = saml_url_match.group(1).replace('&amp;', '&') if saml_url_match else 'https://portal.university.be/login-saml'

    saml_data = {
        'SAMLResponse': saml_response.group(1),
        'RelayState': relay_state.group(1) if relay_state else ''
    }
    r = session.post(saml_url, data=saml_data, timeout=20, allow_redirects=True)

    # Vérification
    if '/login' in r.url:
        raise Exception(f"Échec de connexion SAML — toujours sur login: {r.url}")

    return session
```

## Vérification

```python
session = henallux_login()
r = session.get('https://portail.henallux.be')
print("Connecté:", '/login' not in r.url)
print("Titre:", re.search(r'<title>([^<]+)</title>', r.text).group(1))
```

## Récupération du planning (iCal)

Un script dédié utilise Playwright (headless Chromium) pour se connecter au portail et extraire les événements du calendrier FullCalendar.

```bash
# Récupérer le planning et générer un fichier iCal
python3 /home/hermes/scripts/henallux_planning_to_ical.py --days-ahead 90
```

### Fichiers produits

| Fichier | Description |
|---------|-------------|
| `~/.hermes/data/henallux/planning.ics` | Fichier iCal (abonnement calendrier) |
| `~/.hermes/data/henallux/planning.json` | Données brutes (810+ événements) |
| `~/.hermes/data/henallux/planning.hash` | Hash SHA256 pour détection de changement |

### Cron job

- **henallux-planning-check** : tous les jours de semaine à 7h, vérifie si le planning a changé.
  - Si changement → notifie Antoine avec les cours du jour et examens à venir
  - Si pas de changement → silencieux

### Structure d'un événement

```json
{
  "title": "Matière - Enseignant - Salle - Site",
  "start": "2025-09-19T10:30:00Z",
  "end": "2025-09-19T12:20:00Z",
  "allDay": false,
  "extendedProps": {
    "subject": "Nom de la matière",
    "teacher": "NOM Prénom",
    "location": "Salle - Campus",
    "details": "Détails formatés HTML",
    "text": "Texte court",
    "created_date": "02/06/2026 19:09",
    "modified_date": "05/09/2025 10:27",
    "ues": ""
  }
}
```

### Abonnement calendrier

Le planning est synchronisé directement dans iCloud via CalDAV :

- **Calendrier iCloud** : "Hénallux" (créé automatiquement)
- **Synchronisation** : `python3 /home/hermes/scripts/henallux_planning_to_ical.py --icloud`
- Les événements apparaissent automatiquement sur tous les appareils Apple connectés au même compte iCloud

Le cron job `henallux-planning-check` (7h, jours de semaine) lance la synchro iCloud automatiquement si des changements sont détectés.

### Changements détectés automatiquement

Le script compare le hash SHA256 des événements. Si le planning change (cours ajouté/supprimé/modifié), le hash change et le iCal est regénéré.

## MyDocs — Documents administratifs

MyDocs (`mydocs.henallux.be`) utilise la même authentification Keycloak. Accès aux documents :

| Section | URL | Contenu |
|---------|-----|---------|
| PAEs | `mydocs.henallux.be/paes/XXXXX` | Programmes annuels (PDF) |
| Bulletins | `mydocs.henallux.be/bulletins/XXXXX` | Relevés de notes |
| Factures | `mydocs.henallux.be/factures/XXXXX` | Minerval |
| Attestations | `mydocs.henallux.be/attestations/XXXXX` | Attestations diverses |

### Téléchargement d'un PAE

1. Se connecter via Keycloak (même flux que le portail)
2. Aller sur `/paes/XXXXX` — le tableau liste les PAEs avec IDs
3. Télécharger via `/download/<doc_id>` — les IDs sont dans les attributs `href` des liens `download`

```python
# Exemple avec Playwright
async with page.expect_download() as dl:
    await page.evaluate('window.location.href = "https://mydocs.henallux.be/download/431319"')
download = await dl.value
await download.save_as('/tmp/PAE.pdf')
```

### Parse du PAE

Le PAE liste toutes les UE (unités d'enseignement) et AcAp (activités d'apprentissage) pour l'année académique. Format :
- `EM###` = code UE
- `H###A/B` = code AcAp
- Chaque matière a un volume horaire entre parenthèses `(48)`
- Résumé en bas : `Bloc 1 : X C - Bloc 2 : Y C - Bloc 3 : Z C`

Utiliser `pdftotext` pour extraire le texte, puis parser avec regex. Voir `references/pae-structure.md` pour le détail du parsing et le profil académique complet d'Antoine.

### Profil académique (Antoine)

D'après le PAE 2025-2026 :
- **Diplôme** : Bachelier en électromécanique, orientation électromécanique et maintenance
- **Département** : Technique d'Arlon
- **Régime** : Bachelier en poursuite d'études (Bloc 1 validé = 0 crédits)
- **Crédits** : 62 (Bloc 2: 42C, Bloc 3: 20C)

Voir `references/pae-structure.md` pour le détail complet des UEs actives, des UEs validées, et la procédure de mise à jour septembre.
Voir `references/cursus-electromecanique-arlon.md` pour la structure complète du cursus (Paysage, 3 blocs, toutes les UEs avec heures et crédits).

## Paysage — Fiches UE (paysage.henallux.be)

**Source de vérité pour la structure des cursus et le détail des UE.** Accessible publiquement, pas d'auth requise. Préférer `curl` au navigateur — le site timeout souvent dans le browser headless mais répond instantanément en HTTP direct.

### Structure du cursus (toutes les UE)

```
GET https://paysage.henallux.be/fr/cursus/49
```

Donne la structure complète du cursus Electromécanique : tous les blocs, UE, codes, crédits, volumes horaires, détail des activités. Format HTML tabulaire.

Chaque UE a un `tr` avec un ID numérique : `tr id="tr226279"`. Le nombre après `tr` est l'ID interne de l'UE, utilisé pour charger sa fiche détaillée (voir ci-dessous).

Voir `references/cursus-structure.md` pour la structure complète avec les IDs Moodle.
Voir `references/cursus-electromecanique-arlon.md` pour le tableau complet par bloc (codes, crédits, heures, activités).

### Fiche détaillée d'une UE (acquis, évaluation, méthodes)

Chaque UE a une page dédiée sur Paysage (`/fr/ue/<id>`) qui charge son contenu via AJAX :

```
GET https://paysage.henallux.be/ue-apercu/fr/<id>
```

Où `<id>` est l'ID numérique trouvé dans la page cursus (ex: `226279` pour EM237).

**Contenu retourné** : HTML complet avec :
- Code UE, intitulé, crédits, volume horaire, quadrimestre, bloc
- Responsable UE, enseignants intervenants
- Langue d'enseignement et d'évaluation
- **Acquis d'apprentissage terminaux** (ce que l'étudiant doit maîtriser)
- **Acquis d'apprentissage spécifiques** par activité
- **Modalités d'évaluation** : répartition précise (ex: travaux 20%, examen 80%), types d'épreuves (audition, lecture, vocabulaire, grammaire appliquée), pondérations 1ʳᵉ et 2ᵉ session
- Méthodes pédagogiques, contenus, supports, sources/références

**Extraction** : le HTML contient beaucoup de whitespace padding. Nettoyer avec :
```bash
curl -sL 'https://paysage.henallux.be/ue-apercu/fr/<id>' | \
  python3 -c "
import re, sys
html = sys.stdin.read()
html = re.sub(r' {100,}', '', html)
html = re.sub(r'<style[^>]*>.*?</style>', '', html, flags=re.DOTALL)
html = re.sub(r'<script[^>]*>.*?</script>', '', html, flags=re.DOTALL)
text = re.sub(r'<br\s*/?>', '\n', html)
text = re.sub(r'<[^>]+>', ' ', text)
text = re.sub(r' +', ' ', text)
text = re.sub(r'\n{3,}', '\n\n', text)
print(text.strip())
"
```

**Mapping ID → code UE** : extraire depuis la page cursus :
```bash
curl -sL 'https://paysage.henallux.be/fr/cursus/49' | \
  grep -oP 'tr id="tr(\d+)".*?<td[^>]*>(EM\d+)</td>' 
```

### Distinction public vs auth

| Donnée | Source | Auth |
|--------|--------|------|
| Structure cursus (liste UE, crédits, heures) | `paysage.henallux.be/fr/cursus/49` | ❌ Public |
| Fiche UE détaillée (acquis, évaluation, méthodes) | `paysage.henallux.be/ue-apercu/fr/<id>` | ❌ Public |
| Cotation officielle (pondérations, barèmes) | `cours.henallux.be/fr/ue/<id>` | ✅ Keycloak |

**Pitfall** : ne pas utiliser `cours.henallux.be` pour les fiches UE descriptives — c'est un routeur JS où tous les liens pointent vers `#`. `paysage.henallux.be` est le bon site pour le descriptif. `cours.henallux.be` ne sert QUE pour la cotation chiffrée (et nécessite auth).

## Cursus (cours.henallux.be)

Le site `cours.henallux.be` liste tous les cursus Hénallux. Navigation via menu dropdown JS.

**Pitfall** : le site utilise un routeur frontend — `page.click()` sur les liens ne déclenche pas toujours la navigation. Résolu avec `force=True` et `page.evaluate()` pour manipuler le DOM.

### Navigation programmatique

```python
# 1. Expand "Sciences et techniques" menu
await page.click('text=Les sciences et techniques', timeout=3000)
# 2. Force-click Electromécanique (dropdown item, pas visible normalement)
await page.click('a.dropdown-item:has-text("Electromécanique")', force=True)
# URL devient: /fr/dep-cursus/50/2025
# 3. Cliquer "Département technique d'Arlon"
await page.evaluate("""() => {
    for (const a of document.querySelectorAll('a')) {
        if (a.textContent.includes('Arlon')) { a.click(); return; }
    }
}""")
```

**Limitation** : la navigation imbriquée (Arlon → cursus spécifique) peut nécessiter plusieurs clics force. Préférer les URLs directes quand connues.

### Cotation officielle (cours.henallux.be)

**Cotation officielle** — `cours.henallux.be/fr/ue/<id>` (nécessite auth Keycloak). L'ID est numérique (ex: 226267 pour EM202).

⚠️ Pour le **descriptif** de l'UE (acquis d'apprentissage, méthodes d'évaluation, contenu), utiliser `paysage.henallux.be/ue-apercu/fr/<id>` — public, pas d'auth. `cours.henallux.be` ne contient QUE la cotation chiffrée.

La page contient dans une `<table>` :
- La liste des activités d'apprentissage (H###A, H###B) avec leurs heures
- Les pondérations par session (1ʳᵉ session, 2ᵉ session)
- La répartition : travail journalier, examens, tests Moodle

**Pattern de cotation type pour une UE du bloc 2 :**

| Par activité (H###X) | 1ʳᵉ session | 2ᵉ session |
|----------------------|-------------|-------------|
| Travail journalier | 20% (bonus, si améliore l'examen) | Idem |
| Examen | 100% (ou 80% si TJ pris) | 100% |

L'examen se décompose généralement en :
- Tests Moodle / exercices : 40%
- Oral théorie + laboratoire : 60%

**Piège d'interprétation** : le travail journalier est un *bonus* conditionnel. Si l'étudiant n'a pas rendu les travaux ou si la note de TJ est inférieure à l'examen, le TJ est ignoré et l'examen vaut 100%.

## Scripts

| Script | Usage |
|--------|-------|
| `/home/hermes/scripts/henallux_planning_to_ical.py` | Récupère le planning → iCal + synchro iCloud CalDAV + filtrage PAE |

### Options

```bash
python3 /home/hermes/scripts/henallux_planning_to_ical.py \
    --icloud          # Push to iCloud CalDAV calendar "Hénallux"
    --days-ahead 90   # Include next N days (default 90)
    --force           # Regenerate even if no changes detected
```

### Nettoyage iCloud après filtrage

Quand des événements sont filtrés par le PAE, ils ne sont plus poussés dans iCloud,
mais les anciens événements **restent** dans le calendrier CalDAV.
Il faut les supprimer manuellement :

```python
import caldav, subprocess
from icalendar import Calendar

# Charger le iCal généré (liste autorisée)
with open('/home/hermes/.hermes/data/henallux/planning.ics', 'rb') as f:
    ok_cal = Calendar.from_ical(f.read())
ok_uids = {e.get('UID', '') for e in ok_cal.walk('VEVENT')}

# Se connecter à iCloud
pw = subprocess.run(['pass', 'show', 'email/icloud'], capture_output=True, text=True).stdout.strip()
client = caldav.DAVClient('https://caldav.icloud.com', 
    username='user@example.com', password=pw)
for cal in client.principal().calendars():
    if 'henallux' in cal.id.lower():
        for evt in cal.events():
            uid = [l.replace('UID:', '') for l in str(evt.data).split('\n') if l.startswith('UID:')]
            if uid and uid[0].strip() not in ok_uids:
                evt.delete()
```

## Moodle (moodle.henallux.be)

Moodle utilise la même authentification Keycloak/SAML que le portail.

### Flux direct Moodle (recommandé)

Inutile de passer par le portail. Aller directement sur Moodle :

```python
# Étape 1 : GET login → redirection Keycloak
r = session.get('https://moodle.henallux.be/login/index.php', timeout=20, allow_redirects=True)
# → redirige vers login.henallux.be/realms/henallux/protocol/saml

# Étape 2 : Extraire l'URL d'action Keycloak + POST credentials (même flux que portail)
action_match = re.search(r'action="(https://login\.henallux\.be[^"]+)"', r.text)
# ... (identique au flux portail : POST username/password → SAMLResponse → POST login/index.php)

# Étape 3 : Vérification — on doit atterrir sur /my/
# Si on est sur /my/, le sesskey est dans la page
```

Ce flux est plus court (3 étapes au lieu de 4) et évite un aller-retour inutile via le portail.

### Sections importantes d'un cours

- **Etudes de cas - Corrigés par l'enseignant** : si cette section existe, c'est la **source de vérité** pour les examens. Ces fichiers contiennent les réponses validées par le professeur. À charger en priorité absolue avant de répondre à des questions d'examen.
- Les "Guides" et "Etudes de cas" sont les énoncés/points de départ — utiles pour comprendre le contexte, mais les corrigés priment.

### Lister les cours inscrits

**Méthode fiable : AJAX (JSON)** — `my/courses.php` charge les cours en JavaScript, le HTML statique est vide. Utiliser l'API AJAX Moodle :

```python
import requests, re, json

# 1. Login + récupérer le sesskey
r = session.get('https://moodle.henallux.be/my/', timeout=30)
sesskey = re.search(r'"sesskey":"(\w+)"', r.text).group(1)

# 2. Appeler l'API de listing des cours
ajax_data = [{
    "index": 0,
    "methodname": "core_course_get_enrolled_courses_by_timeline_classification",
    "args": {"classification": "all", "limit": 50, "offset": 0}
}]
r = session.post(
    f'https://moodle.henallux.be/lib/ajax/service.php?sesskey={sesskey}',
    json=ajax_data, timeout=30
)
courses = r.json()[0]['data']['courses']
# Chaque cours : {id, fullname, shortname, ...}
```

Les IDs de cours sont dans `course['id']`. Format des noms : `CC-EM-B<bloc>-<code>-<nom>`.

**Méthode alternative (HTML)** : `GET https://moodle.henallux.be/my/courses.php` — mais les cours sont chargés dynamiquement, le HTML brut peut ne rien contenir. Préférer l'AJAX.

### Trouver un cours non-inscrit (caché)

Un cours peut exister sur Moodle sans qu'Antoine y soit inscrit (ex: `EM-B2-H237A-Technical English`, ID 12261). Ces cours n'apparaissent PAS dans le listing AJAX ci-dessus.

**Comment les trouver** :
- Chercher dans le HTML du dashboard (`/my/`) les `<option>` du formulaire de calendrier : `value="12261">EM-B2-H237A-Technical English</option>`
- Tenter l'accès direct : `GET https://moodle.henallux.be/course/view.php?id=<id>`
- Si accessible sans erreur → le cours existe, Antoine peut voir son contenu même sans inscription formelle

### Se désinscrire d'un cours

**Pitfall** : l'URL directe `unenrolself.php?courseid=X` ne suffit pas — elle nécessite un `enrolid` 
(l'ID d'inscription personnelle). Cet `enrolid` est unique par étudiant/cours.

**Procédure avec Playwright** :

```python
# 1. Aller sur la page du cours
await page.goto(f'https://moodle.henallux.be/course/view.php?id={course_id}')

# 2. Chercher le lien "Me désinscrire" (contient l'enrolid)
unenroll_url = await page.evaluate('''() => {
    for (const a of document.querySelectorAll('a')) {
        const txt = a.textContent.trim();
        if (txt.includes('désinscrire') || txt.includes('Me désinscrire')) {
            return a.href;  // e.g. ...unenrolself.php?enrolid=19588&courseid=6580
        }
    }
    return null;
}''')

# 3. Naviguer vers ce lien
await page.goto(unenroll_url)

# 4. Cliquer "Continuer" pour confirmer
await page.click('input[type="submit"]')
```

Si le lien n'est pas visible (caché dans un menu dropdown), ouvrir le menu avant :
```python
await page.evaluate('''() => {
    document.querySelectorAll('[data-toggle="dropdown"], .dropdown-toggle').forEach(t => t.click());
}''')
```

### Quels cours désinscrire

Comparer la liste des cours Moodle avec le PAE :
- **Dans Moodle mais PAS dans le PAE** → cours d'une année antérieure déjà réussi → **désinscrire**
- **Dans le PAE mais PAS dans Moodle** → normal, tous les profs ne créent pas d'espace Moodle
- **Dans les deux** → garder

### Cours Moodle d'Antoine (après nettoyage 06/2026)

| Cours Moodle | Équivalent PAE | Statut |
|-------------|----------------|--------|
| CC-B3-EM341-Maintenance et qualité | Maintenance et qualité | ✅ Actif |
| CC-EM-B2-EM245-Électronique et instrumentation | Électronique et instrumentation (EM205) | ✅ Actif |
| CC-EM-B2-H201A-Électricité 4 | Électricité 4 | ✅ Actif |
| CC-EM-B2-H201B-Labo machines électriques 1 | Labo machines électriques 1 | ✅ Actif |
| CC-EM-B2-H202A-Électricité 5 | Électricité 5 | ✅ Actif |
| CC-EM-B2-H202B-Labo machines électriques 2 | Labo machines électriques 2 | ✅ Actif |
| EM-B2-H237A-Technical English | Anglais 2 (EM237) | ✅ Actif (non-inscrit, accessible direct) |

**Désinscrits** (8 cours) : tous les B1 + Gestion éco B2 + DAO B2 — validés en années antérieures.

### Consulter les notes (carnet de notes)

```
https://moodle.henallux.be/grade/report/user/index.php?id=<course_id>
```

Affiche le rapport individuel avec pondérations, notes, feedback du prof, et contribution au total. Les IDs de cours sont dans les URLs (`course/view.php?id=NNNN`).

### Désinscription : piège de l'enrolid

**Piège** : l'URL `unenrolself.php?courseid=X` seule ne suffit PAS — elle nécessite aussi `enrolid` (ID d'inscription personnel, unique par étudiant×cours). Sans `enrolid` → erreur "Un paramètre requis (enrolid) est manquant".

**Procédure correcte** :
```python
# 1. Aller sur la page du cours
await page.goto(f'https://moodle.henallux.be/course/view.php?id={course_id}')
# 2. Chercher le lien "Me désinscrire" dans le DOM
unenroll_url = await page.evaluate('''() => {
    for (const a of document.querySelectorAll('a')) {
        if (a.textContent.includes('désinscrire')) return a.href;
    }
    return null;
}''')
# → ex: /enrol/self/unenrolself.php?enrolid=19588&courseid=6580
# 3. Naviguer + confirmer
await page.goto(unenroll_url)
await page.click('input[type="submit"]')
```

Si le lien n'est pas visible (caché dans un menu), ouvrir les dropdowns d'abord :
```python
await page.evaluate('''() => {
    document.querySelectorAll('[data-toggle="dropdown"], .dropdown-toggle')
        .forEach(t => t.click());
}''')
```

### Pièges Moodle

#### Téléchargement direct avec requests (alternative à Playwright)

**Quand ça marche** : pour beaucoup de ressources Moodle standards (`mod/resource/view.php?id=X`), un simple `requests.get()` avec la session authentifiée retourne directement le fichier (Content-Type: `application/pdf`, `application/vnd.openxmlformats-officedocument.word`, etc.). Pas besoin de Playwright.

```python
r = session.get(f'https://moodle.henallux.be/mod/resource/view.php?id={resource_id}',
                timeout=30, allow_redirects=True)
ct = r.headers.get('Content-Type', '')
if 'application/pdf' in ct:
    with open('/tmp/file.pdf', 'wb') as f:
        f.write(r.content)
elif 'officedocument' in ct:
    with open('/tmp/file.docx', 'wb') as f:
        f.write(r.content)
```

**Quand ça ne marche PAS** : ressources interactives, assignments, URLs externes, pages HTML. Dans ces cas, fallback sur Playwright.

**Pitfall** : le `Content-Disposition` peut être `inline` — le fichier est téléchargé mais le nom n'est pas forcément dans le header. Le `suggested_filename` Playwright est plus fiable pour le nommage.

#### Téléchargement Playwright : "Download is starting"

**Piège** : les ressources Moodle déclenchent un téléchargement direct pendant `page.goto()`. `expect_download()` échoue avec `Page.goto: Download is starting`. Le fichier est bien téléchargé mais pas intercepté.

**Solution** : utiliser un handler global `page.on('download', ...)` avant tout goto, et naviguer avec `wait_until='commit'` au lieu de `'networkidle'`. Faire un goto vers `/my/` d'abord pour stabiliser le contexte. Voir la section "Préparation aux examens" pour le code complet.

#### Pages HTML servies comme ressources

**Piège** : les ressources Moodle de type « Page » (créées via l'éditeur intégré) ont `modtype_resource` mais `mod/resource/view.php?id=X` renvoie du `text/html` — pas un fichier binaire. Le fallback d'extension devine `.pdf` et produit un fichier qui contient du HTML, pas un PDF.

**Détection** : `Content-Type: text/html` dans la réponse → ressource Page.

**Correction** : sauvegarder en `.html`. Le contenu est le HTML complet de la page.

#### Fichiers .docx déguisés en .pdf

**Piège** : des ressources Moodle affichées comme "Fichier PDF" sont des `.docx`. `pdftotext` échoue, le fichier commence par `PK`.

**Détection** : `file mon.pdf` → `Microsoft Word 2007+`

**Extraction** :
```python
import zipfile, xml.etree.ElementTree as ET
with zipfile.ZipFile('/tmp/fichier.docx') as z:
    xml = z.read('word/document.xml')
root = ET.fromstring(xml)
ns = {'w': 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}
for p in root.iter(f'{{{ns["w"]}}}p'):
    texts = [t.text for t in p.iter(f'{{{ns["w"]}}}t') if t.text]
    if texts: print(''.join(texts))
```

#### Déconnexion après `unenrolself.php`

Après clic "Continuer", Moodle redirige vers le dashboard sans message. Les cours désinscrits peuvent encore apparaître dans `my/courses.php` (cache). Vérifier après quelques heures.



### Session courte
Les sessions Keycloak expirent rapidement. Utiliser `rememberMe: on` et bien conserver les cookies (`KEYCLOAK_SESSION`, `KEYCLOAK_IDENTITY`, `portail_session`, `XSRF-TOKEN`).

### Pas de 2FA actuellement
Le flux ne demande pas de TOTP/OTP. Si ça change, il faudra détecter l'étape supplémentaire.

### Pas d'API REST publique
Le portail est un site web classique. Toute interaction nécessite de parser du HTML. Pas de token API ni d'endpoint JSON documenté.

### Compte vs email
L'username pour Keycloak est l'email complet `student@university.be` (pas juste `etuXXXXX`).

### iCloud : les événements filtrés ne sont pas supprimés automatiquement

**Piège** : quand le script filtre des événements (PAE mis à jour, UE validée), il cesse de les *pousser* dans iCloud, mais les anciens événements déjà dans le calendrier CalDAV **restent**. Résultat : l'iPhone affiche encore des cours supprimés du planning.

**Solution** : après chaque synchro `--icloud`, comparer les UIDs du iCal généré avec ceux présents dans le calendrier CalDAV, et supprimer ceux qui ne sont plus dans le iCal. Le script intègre cette logique, mais un `--force` seul ne nettoie pas — il faut explicitement lancer le nettoyage ou le script complet.

### Cours déjà validés mais encore au planning

**Piège** : le portail Hénallux liste les cours pour TOUS les étudiants inscrits à une matière, pas seulement ceux qui doivent la suivre. Un étudiant en poursuite d'études qui a déjà validé une UE peut voir les cours de cette UE apparaître dans son planning.

**Détection automatique par PAE** : le script `henallux_planning_to_ical.py` parse le PAE (`PAE_latest.pdf`) avec `pdftotext` et extrait toutes les matières actives. Chaque événement du planning est comparé (fuzzy match) à cette liste. Un événement dont la matière n'apparaît PAS dans le PAE est automatiquement exclu.

**Pas de liste manuelle** : le filtre `should_exclude_event()` utilise `parse_pae_subjects()` comme source de vérité. Il n'est plus nécessaire de maintenir `EXCLUDED_UES`/`EXCLUDED_SUBJECTS` à la main — il suffit de garder `PAE_latest.pdf` à jour.

**Nettoyage iCloud** : quand des événements sont filtrés (PAE mis à jour, UE validée), les anciens événements déjà poussés dans iCloud ne sont PAS supprimés automatiquement. Il faut les nettoyer :

```python
# Après chaque synchro --icloud, vérifier et supprimer les événements obsolètes
# Comparer les UIDs du iCal généré avec les UIDs dans le calendrier CalDAV
# Supprimer tout événement CalDAV dont l'UID n'est plus dans le iCal
```

Ce nettoyage est intégré dans le script.

### Rentrée septembre — mise à jour PAE et planning

Chaque septembre, le PAE change (nouvelle année académique). Procédure :

1. Télécharger le nouveau PAE sur `mydocs.henallux.be/paes/XXXXX` (le plus récent)
2. Le sauvegarder dans `~/.hermes/data/henallux/` et mettre à jour le lien `PAE_latest.pdf`
3. **Le filtre PAE s'adapte automatiquement** : `parse_pae_subjects()` extrait les nouvelles matières, tout événement hors-PAE est exclu
4. Relancer `henallux_planning_to_ical.py --icloud --force` pour pousser le nouveau planning
5. Nettoyer les anciens événements iCloud qui ne correspondent plus (comparaison UIDs)
6. Le cron `henallux-planning-check` (7h, lun-ven) continue de tourner

Un rappel iCloud existe pour le 01/09/2026. Un todo Hermes est également créé.

## Préparation aux examens

Pour préparer un examen (ex: "Électricité 5 demain") :

1. **Identifier le code UE** → via `paysage.henallux.be/fr/cursus/49` ou `references/cursus-structure.md`
2. **Trouver le cours Moodle** → chercher le code AcAp dans `my/courses.php` (ex: H202A)
3. **Priorité #1 : chercher les corrigés de l'enseignant** → section "Etudes de cas - Corrigés par l'enseignant" sur la page du cours. Ce sont les réponses **validées par le prof**, source de vérité absolue pour l'examen. Les guides et études de cas sont des points de départ, mais les corrigés priment.
4. **Explorer toutes les ressources** : chapitres, études de cas, questions d'examen, corrigés
5. **Télécharger les documents** : attention au piège Playwright ci-dessous
6. **Croiser avec le planning** : vérifier la date/heure/salle dans le JSON planifié

### Piège TTS : voix française obligatoire pour les vocaux

**Problème** : le provider Edge TTS par défaut utilise une voix anglaise, même quand le texte est en français. Résultat : vocaux avec accent anglais incompréhensibles.

**Solution Edge (gratuit)** : configurer une voix française dans Hermes :
```bash
hermes config set tts.edge.voice fr-BE-CharlineNeural
```

**Solution ElevenLabs (qualité pro, gratuit jusqu'à 10k chars/mois)** : quand la qualité Edge ne suffit pas :
```bash
# 1. Ajouter la clé dans ~/.hermes/.env : ELEVENLABS_API_KEY=*** 2. Basculer le provider
hermes config set tts.provider elevenlabs
```

Voix françaises Edge disponibles : `fr-BE-CharlineNeural` (belge), `fr-FR-HenriNeural` (France), `fr-CA-AntoineNeural` (canadien). Voir `references/tts-french-voices.md` pour la liste complète.

### Téléchargement massif et synchronisation OneDrive

Pour charger tous les documents d'un cours Moodle dans un dossier OneDrive school :

```python
# 1. Login Moodle (flux direct Keycloak/SAML) + récupération sesskey
# 2. Lister les ressources du cours via HTML scraping (course/view.php?id=XXXX)
#    → regex: <li class="activity ... modtype_resource" ... data-id="NNN">
#    → extraire le nom (instancename) et l'URL (mod/resource/view.php?id=NNN)
# 3. Télécharger chaque ressource via requests.get() (pas Playwright)
#    → Content-Disposition header donne le nom du fichier
#    → Content-Type détermine l'extension de fallback
# 4. Uploader vers OneDrive school via onedrive_school.py upload
```

**Pattern complet** (vu en session) : login → sesskey → HTML scrape resources → download loop via requests → upload loop via onedrive_school.py. Pour 15 fichiers (90 Mo) : ~30s total.

**Piège** : `core_course_get_contents` (AJAX) peut retourner `error: true` même quand le scraping HTML fonctionne. Toujours avoir le fallback HTML.

**Piège** : les ressources de type "Page" Moodle renvoient `Content-Type: text/html`. Détecter et sauvegarder en `.html` (pas `.pdf`).

### Piège PDF : pdftotext retourne vide = PDF image/scanné

**Symptôme** : `pdftotext mon.pdf -` ne produit aucune sortie (0 ligne) mais `pdfinfo` montre N pages et `pdftoppm` extrait des images correctement.

**Cause** : PDF constitué d'images (scans, slides exportés en images) sans couche texte OCR.

**Détection** :
```bash
pdfinfo mon.pdf  # si "Pages: 16" mais pdftotext → vide
```

**Contournement** :
```bash
# Extraire les pages en images
pdftoppm -r 200 mon.pdf /tmp/pages
# → /tmp/pages-01.ppm, /tmp/pages-02.ppm, ...

# Puis OCR (tesseract) ou chercher l'info ailleurs
# Dans le syllabus Hénallux, les chapitres 1-5 couvrent souvent 
# le même contenu que les modules spécialisés
```

### Piège Playwright : "Download is starting" sur les ressources Moodle

**Problème** : beaucoup de ressources Moodle (`mod/resource/view.php?id=X`) déclenchent un téléchargement **pendant** la navigation. `page.goto()` avec `expect_download()` échoue systématiquement : l'erreur `Page.goto: Download is starting` masque un download qui a effectivement eu lieu.

**Solution fiable — handler global** :
```python
# Configurer un handler GLOBAL avant tout goto
downloaded_files = {}
page.on('download', lambda dl: dl.save_as(f'/tmp/{dl.suggested_filename}'))

# Login d'abord, puis télécharger
page.goto('https://moodle.henallux.be/my/', wait_until='networkidle')
page.goto('https://moodle.henallux.be/mod/resource/view.php?id=XXXXX', wait_until='commit')
page.wait_for_timeout(3000)  # Laisser le download se terminer
```

⚠️ **Important** :
- Utiliser `wait_until='commit'` et pas `'networkidle'` (le download démarre avant que la page soit idle)
- Faire un `page.goto()` vers une page Moodle stable (`/my/`) **avant** d'attaquer les ressources — ça stabilise le contexte de navigation
- Le fichier téléchargé garde son nom d'origine (ex: `Groupe5-Stockage.docx`)
- Si le fichier est corrompu (ZIP invalide), le re-télécharger avec le handler global — la 2e tentative est propre

**Anti-pattern** : `expect_download()` en bloc `with` autour de `page.goto()`. Ne fonctionne pas sur Moodle.
**Anti-pattern** : tenter de télécharger avec `requests` + cookies Playwright. Les cookies de session ne survivent pas au contexte.
**Script réutilisable** : `scripts/moodle_batch_download.py` — login + batch download avec handler global.

### Mapping codes UE → Moodle pour le cursus EM Arlon

Voir `references/cursus-structure.md` pour le tableau complet avec les IDs Moodle.
