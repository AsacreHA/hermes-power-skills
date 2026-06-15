#!/usr/bin/env python3
"""
Cleanup iCloud INBOX: Delete all emails matching a list of senders.

iCloud caveats (discovered in practice):
  - `from:sender` syntax is IGNORED by iCloud's IMAP search — use grep on output
  - iCloud pagination cache causes emails to "reappear" after deletion
  - Solution: multi-pass loop (list → delete → re-list → delete) until clean
  - Batch-of-10 deletion is fastest; ID-by-ID times out at 300s for 100+ emails
  - ~200 emails clean in 30-60s

Usage:
  # 1. Edit SENDER_PATTERNS below to your needs
  # 2. Edit SPECIAL_FILTERS if needed (Orange, etc.)
  # 3. Run:
  python3 ~/.hermes/skills/email/icloud-email/scripts/cleanup-icloud.py

Full blacklist by category: ~/.hermes/skills/email/icloud-email/references/blacklisted-senders.md
"""

import subprocess
import re

# ═══════════════════════════════════════════════════════════════════════
#  CONFIGURATION — Edit these before running
# ═══════════════════════════════════════════════════════════════════════

SENDER_PATTERNS = [
    # === E-commerces / marketplace ===
    "AliExpress", "Banggood", "DHgate", "Fnac", "Footshop",
    "Cults", "Dafy Moto", "Pimoroni", "Microchip Technology",
    "Motea", "Mon.Droguiste", "Tout pour Phone", "Desktronic",
    "ANYCUBIC", "NACHOS", "Auto5", "RenderHub",
    # === Agents d'achat chinois ===
    "Wegobuy", "OOPBUY",
    # === Marketing / newsletters ===
    "Lavenir", "L'Avenir", "ParuVendu", "RMC BFM", "IKEA Family",
    "BNP Paribas Fortis", "PlayStation", "Namecheap", "2ememain",
    "Yoojo", "Commercial Telecom", "MyGLS", "Mondial Relay",
    "OneBlade", "RAD", "Littlstar", "Basic-Fit", "Reddit",
    "Vinted", "YouTube",
    # === Sensitive marketing ===
    "Ryanair", "Sony", "Spotify", "Can-Am", "Ruroc",
    "Adam & Eve", "adultempire", "adultdvd", "CBD DISCOUNTER",
    "Zamnesia", "Proscenic", "StockX",
    # === Crypto / finance douteuse ===
    "Zoomex",
    # === Tellermedia / Eltemedia group ===
    "Eltemedia", "Tellermedia", "Werken met Merken",
    "Testament.be", "Helan", "Belgisch Advies",
    # === Transport / colis ===
    "bpost", "Colis Prive", "Colis Privé",
    # === Services supprimés ===
    "Revolut", "IFTTT", "Chelsea with IFTTT",
    "Verisure", "SIXT", "Mr Energie", "LDLC",
    "Abrège", "ATM Viaggiate",
    "Doccle", "Crelan", "Delivery Experience",
    "Rockstar Games", "Rockstar",
    "Farmaline", "GYFP", "Riser", "Francofolies", "MuscleWiki",
    "VSCO", "QuadLock", "Tufzen", "Shopping Cora",
    "Helio", "CodeIPTV", "Uber Schneider", "Otronic",
    "Google Cloud", "Google Maps",
    "Crowdcube", "Facebook",
    "comptes Microsoft",
    "Overwolf", "Prezi", "Mojo",
    "iCloud", "Apple",
    "RAD",
    "noreplyOR", "Orange Thank",
]

# Special filters: for senders that need selective deletion (e.g. keep invoices)
# Format: { "sender_keyword": { "keep": ["keyword1", "keyword2"] } }
# Emails matching the sender AND containing a keep-keyword in the subject are PRESERVED.
ORANGE_KEEP_KEYWORDS = [
    "facture", "paiement", "payez", "impayé", "impayée", "rappel", "dernière"
]

# ═══════════════════════════════════════════════════════════════════════
#  DO NOT EDIT BELOW THIS LINE
# ═══════════════════════════════════════════════════════════════════════

pat = re.compile("|".join(SENDER_PATTERNS), re.IGNORECASE)
orange_keep = re.compile("|".join(ORANGE_KEEP_KEYWORDS), re.IGNORECASE)

total = 0
print(f"Patterns: {len(SENDER_PATTERNS)} sender keywords")
print("Starting multi-pass batched cleanup...\n")

for iteration in range(20):
    r = subprocess.run(
        ["himalaya", "envelope", "list", "--page", "1", "--page-size", "2000"],
        capture_output=True, text=True, timeout=30
    )

    lines = [
        l for l in r.stdout.split("\n")
        if "|" in l and not l.startswith("|-") and l.strip()
    ]

    ids = []
    for line in lines:
        parts = [p.strip() for p in line.split("|")]
        if len(parts) >= 6 and parts[1].isdigit():
            exp = parts[4]
            sujet = parts[2]

            # Match contre les patterns
            if pat.search(exp):
                ids.append(parts[1])
            # Orange : ne supprimer que les pubs, garder factures/rappels
            elif "Orange" in exp:
                if not orange_keep.search(sujet):
                    ids.append(parts[1])

    if not ids:
        print(f"✅ Cleanup complete: {total} emails deleted")
        break

    # Batch-of-10 deletion (ID-by-ID times out at 300s for 100+ emails)
    for i in range(0, len(ids), 10):
        batch = ids[i:i+10]
        subprocess.run(
            ["himalaya", "message", "delete"] + batch,
            capture_output=True, text=True, timeout=20
        )

    total += len(ids)
    print(f"  Pass {iteration + 1}: {len(ids)} deleted (running total: {total})")

    if iteration >= 19:
        print("⚠️  Stopped after 20 iterations — some emails may remain")
        print("   Run again to catch any remaining.")
