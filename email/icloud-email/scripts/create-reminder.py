#!/usr/bin/env python3
"""Crée un rappel dans iCloud Reminders via CalDAV.
Usage: python3 create-reminder.py "Titre" [--due YYYY-MM-DD] [--priority 1-9] [--notes "Détails"] [--list "Liste"]
"""
import caldav, uuid, subprocess, sys, argparse
from datetime import datetime, date
from icalendar import Calendar, Todo

def main():
    parser = argparse.ArgumentParser(description="Crée un rappel iCloud via CalDAV")
    parser.add_argument("title", help="Titre du rappel")
    parser.add_argument("--due", help="Date d'échéance (YYYY-MM-DD ou YYYY-MM-DD HH:MM)")
    parser.add_argument("--priority", type=int, choices=range(1,10), help="Priorité (1=élevée, 9=faible)")
    parser.add_argument("--notes", help="Notes/description")
    parser.add_argument("--list", default="Rappels", help="Nom de la liste (défaut: Rappels)")
    args = parser.parse_args()

    pwd = subprocess.run(["pass", "show", "email/icloud"], capture_output=True, text=True).stdout.strip()
    client = caldav.DAVClient(
        url="https://caldav.icloud.com/",
        username="user@example.com",
        password=pwd
    )
    principal = client.principal()
    calendars = principal.calendars()

    target = None
    for c in calendars:
        if args.list.lower() in str(c).lower():
            target = c
            break

    if not target:
        print(f"ERREUR: Liste '{args.list}' non trouvée. Listes disponibles:")
        for c in calendars:
            print(f"  - {c}")
        sys.exit(1)

    cal = Calendar()
    cal.add('prodid', '-//Hermes//iCloudRappel//FR')
    cal.add('version', '2.0')

    todo = Todo()
    todo.add('uid', str(uuid.uuid4()))
    todo.add('summary', args.title)
    todo.add('dtstamp', datetime.now())

    if args.notes:
        todo.add('description', args.notes)

    if args.due:
        try:
            due = datetime.strptime(args.due, "%Y-%m-%d %H:%M")
        except ValueError:
            due = datetime.strptime(args.due, "%Y-%m-%d")
        todo.add('due', due)

    if args.priority:
        todo.add('priority', args.priority)

    cal.add_component(todo)

    ical_data = cal.to_ical()
    if isinstance(ical_data, bytes):
        ical_data = ical_data.decode()

    result = target.save_event(ical_data)
    print(f"✅ Rappel créé: {args.title}")
    if args.due:
        print(f"   Échéance: {args.due}")
    if args.priority:
        levels = {1:"🔥 Élevée", 5:"📌 Moyenne", 9:"⬇️ Faible"}
        print(f"   Priorité: {levels.get(args.priority, str(args.priority))}")
    if args.notes:
        print(f"   Notes: {args.notes}")
    print(f"   Liste: {target}")

if __name__ == "__main__":
    main()
