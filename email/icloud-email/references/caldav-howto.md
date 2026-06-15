# iCloud CalDAV — Calendriers & Rappels

## Connexion

```
URL:      https://caldav.icloud.com/
User:     user@example.com
Password: pass show email/icloud  (mot de passe spécifique à l'application)
```

## Calendriers disponibles

| Nom | ID | Usage |
|---|---|---|
| Rappels ⚠️ | UUID (4abe...) | Rappels iCloud (VTODO) |
| Personnel | `home` | Calendrier perso |
| Travail | `work` | Calendrier travail |
| Calendrier | `z-20201104-...` | Calendrier par défaut |
| Family | hash (251fd5...) | Calendrier famille |

## Créer un rappel (VTODO)

```python
import caldav, uuid, subprocess
from datetime import datetime
from icalendar import Calendar, Todo

pwd = subprocess.run(["pass", "show", "email/icloud"], capture_output=True, text=True).stdout.strip()
client = caldav.DAVClient(
    url="https://caldav.icloud.com/",
    username="user@example.com",
    password=pwd
)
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

## Créer un événement (VEVENT)

```python
from icalendar import Event
from datetime import datetime, timedelta

cal = Calendar()
cal.add('prodid', '-//Hermes//cal//FR')
cal.add('version', '2.0')

event = Event()
event.add('uid', str(uuid.uuid4()))
event.add('summary', "Titre de l'événement")
event.add('dtstart', datetime(2026, 6, 1, 10, 0, 0))
event.add('dtend', datetime(2026, 6, 1, 11, 0, 0))
event.add('dtstamp', datetime.now())
cal.add_component(event)

calendrier = [c for c in principal.calendars() if "Personnel" in str(c)][0]
calendrier.save_event(cal.to_ical().decode())
```

## Bugs connus

- `cal.get_properties(...)` plante sur certains calendriers avec
  `AttributeError: 'str' object has no attribute 'xmlelement'` (bug caldav 3.x)
- Contournement : utiliser `str(cal)`, `cal.url`, `cal.name` (attention : deprecated)
- Les rappels sont des VTODO, pas des VEVENT — les deux sont acceptés par iCloud
