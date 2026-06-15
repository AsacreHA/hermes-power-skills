# Rexel — Analyse des bons de livraison

## Accès

Les bons de livraison Rexel sont stockés sur OneDrive :

```
Henallux/livraisons/REXEL_<N°_bon>_<date>.pdf
Henallux/commande/commande_rexel_complete.xlsx  (liste des 158 articles commandés)
```

⚠️ **Piège nom de dossier :** Le dossier projet est `Henallux` (sans accent), pas `Hénallux`. Un dossier `Hénalluxxx` (avec accent) existe aussi mais contient des archives scolaires, pas les commandes.

## Extraction

```bash
for pdf in OneDrive/Henallux/livraisons/*.pdf; do
  pdftotext -layout "$pdf" - | head -40
done
```

`pdftotext -layout` préserve la structure tabulaire des bons.

## Structure d'un bon de livraison Rexel

Chaque bon contient :

| Champ | Emplacement | Exemple |
|---|---|---|
| N° bon | Header, après "Note d'envoi consolidée" | `1196831` |
| Date | "Date d'envoi" | `23/03/26` |
| Client | "HENALLUX ARLON" + adresse Callemeyn | Client 1008945 |
| N° commande | "OR/" dans la section référence | `OR/ 6295384` |
| Traitée par | "Traiteé par" | `BAS-Jean-Francois Petit` |
| Articles | Tableau Colli/Article/Description/Qté/Unité | — |

### Annotations critiques

| Annotation (PDF) | Signification |
|---|---|
| `verkeerd geleverd` | Article livré par erreur → remplacement en cours |
| `verkeerd in de doos` | Erreur dans le colis → retour demandé |
| `GRATUIT` dans la référence | Relivraison sans frais (article manquant/incorrect précédemment) |
| `Délai estimé : X semaines` | Article en rupture, livré plus tard |

### Exemple d'article

```
N° Colli    Article              Description                    Qté   Unité
2983160     CBLVTBS0,75BLRAL...  HO5V-K ECA 0,75 MM2 450/750V  100,00 M
```

## Workflow d'analyse

1. **Lister les bons** → `ls OneDrive/Henallux/livraisons/`
2. **Télécharger avec l'API Graph directe** (token `~/.config/onedrive_token.json`) :
   ```python
   # curl -sL pour suivre les redirects (le token urllib ne gère pas bien les 302)
   subprocess.run(['curl', '-sL', '-o', dest, '-H', f'Authorization: Bearer ***   ```
3. **Extraire avec pdftotext -layout** → article par article
4. **Croiser avec l'Excel** (`commande_rexel_complete.xlsx`) → identifier les écarts

## Contact Rexel

- **Jean-François Petit** — Internal Sales, Rexel Bastogne
- 📧 supplier@company.be · 📞 +32 XX XX XX XX
- En copie : Michaël Martin (supervisor@company.lu) — encadrant Hénallux
