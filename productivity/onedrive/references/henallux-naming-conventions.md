# Conventions de nommage Hénallux — Projet NNB 2025-2026

## Bons de livraison / Réception de commande

Dossier : `Gestion administrative/Commandes/Réception de commande/{Fournisseur}/`

Format : `{Fournisseur}_{Référence}_{Date}.pdf`

| Élément | Format | Exemple |
|---------|--------|---------|
| Fournisseur | Code majuscules | `REXEL`, `PNEUVANO`, `LRJ`, `SEW`, `ETN` |
| Référence | N° commande/bon | `1588048`, `DEL-202603632` |
| Date | `JJ-MM-AA` | `07-06-26` |

### Exemples
- `REXEL_1588048_07-06-26.pdf` — bon Rexel avec n° de commande
- `REXEL_BRA_07-06-26.pdf` — bon Rexel sans n° (initiales contact)
- `PNEUVANO_DEL-202603632_21-05-26.pdf` — bon Pneuvano
- `LRJ_12130_28-05-26.pdf` — bon LRJ
- `LIFTEUROPE_BL_12-06-26.pdf` — nouveau fournisseur sans référence claire

### Dossiers fournisseurs existants
- `ETN/`, `HECTOR/`, `LRJ/`, `PNEUVANO/`, `REXEL/`, `SEW/`, `VVYNGLA/`
- Nouveaux : `LIFTEUROPE/`, `EDP/` (créés 13/06/2026)

## Comptes rendus de réunion

Dossier : `Gestion administrative/Comptes rendus de réunions/`

Format : `compte-rendu de réunion {JJ-MM-AA}.docx`

Template : `compte-rendu de réunion template.docx` (dans le même dossier)

## Fiches techniques / Datasheets

Dossier : `Gestion administrative/Fiches Techniques/électricité - automatisme/`

Format : `{Code Produit}_{description}.pdf` (généralement juste le code produit)

## Commandes Excel

Dossier : `Groupe électricité/Commandes/commandes à faire valider/`

- `commande_rexel_complete.xlsx` — liste fusionnée dédoublonnée (162 articles, 22 888€)
- `Liste rexel 1.xls` à `Liste rexel 4.xls` — listes sources avec annotations couleurs

### Code couleur Excel (Liste 3)
- 🟢 `FF00B050` (vert) = livré
- 🟢 `FF92D050` (vert clair) = partiellement livré
- 🔴 `FFFF5050` / `FFFF0000` (rouge) = à retourner
- 🟠 `FFCC3300` (orange) = retour partiel
- ⬜ Pas de couleur = non livré

## Offres fournisseurs

Dossier : `Gestion administrative/Commandes/Réception de commande/{Fournisseur}/`

Format : `OFFRE_{Fournisseur}_{Référence}.pdf`

- `OFFRE_SEW_0425327891.pdf` — moteurs SEW (3 029€)
- `OFFRE_ETN_25309.pdf` — chaîne IGUS (354€)
