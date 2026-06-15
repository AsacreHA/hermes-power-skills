#!/usr/bin/env python3
"""Batch download Moodle resources via Playwright with global download handler.

Usage:
  python3 moodle_batch_download.py 366345 367912 367913 /tmp/downloads/

Each arg before the last is a Moodle resource ID.
The last arg is the output directory.
"""

import subprocess, os, sys, time
from playwright.sync_api import sync_playwright


def main():
    if len(sys.argv) < 3:
        print(f"Usage: {sys.argv[0]} <resource_id1> [resource_id2...] <output_dir>")
        sys.exit(1)

    *resource_ids, output_dir = sys.argv[1:]
    os.makedirs(output_dir, exist_ok=True)

    password = subprocess.run(
        ['pass', 'show', 'email/henallux'],
        capture_output=True, text=True
    ).stdout.strip()

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            user_agent='Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/120.0.0.0 Safari/537.36'
        )
        page = context.new_page()

        # Global download handler (MUST be set before any goto)
        downloaded = {}
        def on_download(dl):
            fname = dl.suggested_filename
            path = os.path.join(output_dir, fname)
            dl.save_as(path)
            downloaded[fname] = path

        page.on('download', on_download)

        # Login
        print("🔑 Connexion Keycloak...")
        page.goto('https://portal.university.be/login', wait_until='networkidle')
        page.fill('input#username', 'student@university.be')
        page.fill('input#password', password)
        try:
            page.check('input#rememberMe')
        except:
            pass
        page.click('input#kc-login')
        page.wait_for_load_state('networkidle')
        page.wait_for_timeout(3000)
        content = page.content()
        if 'SAMLResponse' in content:
            page.wait_for_timeout(3000)
        print("✓ Connecté\n")

        # Stabiliser : aller sur /my/ d'abord
        page.goto('https://moodle.henallux.be/my/', wait_until='networkidle')
        page.wait_for_timeout(1000)

        # Télécharger chaque ressource
        ok = 0
        for rid in resource_ids:
            downloaded.clear()
            url = f'https://moodle.henallux.be/mod/resource/view.php?id={rid}'

            try:
                # wait_until='commit' pour ne pas bloquer sur le download
                page.goto(url, timeout=20000, wait_until='commit')
                page.wait_for_timeout(2000)

                if downloaded:
                    for fname, fpath in downloaded.items():
                        size = os.path.getsize(fpath)
                        print(f"  ✓ [{rid}] {fname} ({size} bytes)")
                        ok += 1
                else:
                    print(f"  ⚠ [{rid}] rien téléchargé")
            except Exception as e:
                # "Download is starting" est normal sur Moodle
                page.wait_for_timeout(2000)
                if downloaded:
                    for fname, fpath in downloaded.items():
                        size = os.path.getsize(fpath)
                        print(f"  ✓ [{rid}] {fname} ({size} bytes)")
                        ok += 1
                else:
                    print(f"  ✗ [{rid}] échoué: {str(e)[:100]}")

        context.close()
        browser.close()

    print(f"\n✅ {ok}/{len(resource_ids)} fichiers téléchargés → {output_dir}/")


if __name__ == '__main__':
    main()
