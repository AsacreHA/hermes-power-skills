#!/usr/bin/env python3
"""Vider définitivement la corbeille iCloud (Deleted Messages).

himalaya message delete depuis la corbeille ne supprime pas définitivement
(bug connu : il répond "removed from INBOX" et les emails réapparaissent).
Ce script passe par IMAP direct pour faire STORE +FLAGS \Deleted puis EXPUNGE.
"""

import imaplib
import subprocess
import sys
import time


def main():
    # Récupérer le mot de passe
    pwd = subprocess.run(
        ["pass", "show", "email/icloud"],
        capture_output=True,
        text=True
    ).stdout.strip()

    if not pwd:
        print("❌ Impossible de récupérer le mot de passe iCloud", file=sys.stderr)
        sys.exit(1)

    # Connexion IMAP
    print("🔌 Connexion IMAP iCloud...")
    mail = imaplib.IMAP4_SSL("imap.mail.me.com", 993)
    mail.login("user@example.com", pwd)
    print("✅ Connecté")

    # Sélectionner la corbeille
    status, data = mail.select('"Deleted Messages"')
    count = int(data[0])
    print(f"📂 Deleted Messages: {count} messages")

    if count == 0:
        print("✅ Corbeille déjà vide.")
        mail.logout()
        return

    # Récupérer tous les IDs
    status, msg_ids = mail.search(None, "ALL")
    ids = msg_ids[0].split()
    total = len(ids)
    print(f"📧 {total} messages à supprimer définitivement")

    # Flag \Deleted par lots de 100
    batch_size = 100
    deleted = 0
    for i in range(0, total, batch_size):
        batch = ids[i:i + batch_size]
        id_str = b','.join(batch)
        mail.store(id_str, '+FLAGS', '\\Deleted')
        deleted += len(batch)
        print(f"  Flagged {deleted}/{total}")
        time.sleep(0.1)

    # Expunge
    print("🧹 Expunge...")
    mail.expunge()
    print("✅ Expunge terminé")

    # Vérification
    status, data = mail.select('"Deleted Messages"')
    remaining = int(data[0])
    print(f"\n📊 Restants dans la corbeille : {remaining}")

    if remaining == 0:
        print("🎉 Corbeille vidée avec succès !")
    else:
        print(f"⚠️ Il reste {remaining} messages — relancer le script.")

    mail.logout()


if __name__ == "__main__":
    main()
