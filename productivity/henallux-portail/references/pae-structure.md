# Profil académique d'User

Mis à jour : 02/06/2026 (source : PAE 2025-2026 via mydocs.henallux.be)

## Identité académique

- **Nom** : User
- **Matricule** : XX.XXX.XXX.XXX (NLLXXXXX)
- **Diplôme** : Bachelier en électromécanique, orientation électromécanique et maintenance
- **Département** : Technique d'Arlon
- **Régime** : Bachelier en poursuite d'études
- **Année académique** : 2025/2026

## Crédits PAE 2025-2026

- **Total** : 62 crédits
- **Bloc 1** : 0 C (entièrement validé)
- **Bloc 2** : 42 C
- **Bloc 3** : 20 C

## UEs actives (PAE 2025-2026)

### Bloc 2 (42 crédits)

| Code UE | Intitulé | Crédits | Heures | AcAp principales |
|---------|----------|---------|--------|------------------|
| EM201 | Électrotechnique 1 | 4 | 48 | Électricité 4 + Labo machines élec 1 |
| EM202 | Électrotechnique 2 | 5 | 60 | Électricité 5 + Labo machines élec 2 |
| EM203 | Circuits électriques 3 | 4 | 48 | Technologies élec 2 + Appl pratiques élec |
| EM204 | Électronique appliquée | 4 | 48 | Électronique + Labo électronique |
| EM205 | Électronique et instrumentation | 4 | 48 | Instrumentation capteurs + Appl pratiques |
| EM216 | Conception mécanique 3 | 3 | 36 | DAO 3 |
| EM217 | Fabrication numérique | 4 | 48 | Fabrication numérique |
| EM226 | Automatismes 2 | 6 | 72 | Régulation + Automates prog 2 |
| EM237 | Anglais 2 | 2 | 24 | Technical English |
| EM246 | Gestion de projet | 6 | 72 | Études et dév élec-méc 2 |

### Bloc 3 (20 crédits)

| Code UE | Intitulé | Crédits | Heures | AcAp principales |
|---------|----------|---------|--------|------------------|
| EM317 | Génie électrique | 5 | 60 | Électricité 6 + Appl pratiques génie élec |
| EM323 | Énergétique et climatisation | 5 | 60 | Énergétique et clim + Appl pratiques |
| EM334 | Systèmes automatisés | 5 | 60 | Systèmes auto + Pneumatique/hydraulique (12h) |
| EM341 | Maintenance et qualité | 5 | 60 | Maintenance et qualité + Appl pratiques |

## UEs validées (années antérieures)

### 2024-2025

| Code UE | Intitulé | Crédits | Notes |
|---------|----------|---------|-------|
| EM219 | Énergétique des systèmes 1 | 3 | Validé |
| EM220 | Énergétique des systèmes 2 | 2 | Validé |
| EM227 | Pneumatique et hydraulique 1 | 4 | Validé (Hydraulique 36h + Pneumatique 24h) |
| EM238 | Gestion économique et entrepreneuriale | 2 | Validé |

### Bloc 1 (entièrement validé)

Toutes les UEs EM101 à EM145 (20 UEs, 60 crédits).

## Notes importantes pour le filtrage automatique

Le script `henallux_planning_to_ical.py` parse le PAE (`PAE_latest.pdf`) avec `pdftotext` et extrait les matières actives. Tout événement du planning dont la matière n'apparaît pas dans le PAE est automatiquement exclu.

Les UEs validées en 2024-2025 ne sont PAS dans le PAE 2025-2026 → leurs événements planning sont donc automatiquement filtrés. Pas besoin de liste manuelle.

## Septembre 2026

Antoine commence ses cours restants de Bloc 3. Procédure :
1. Télécharger le nouveau PAE sur mydocs
2. Mettre à jour `PAE_latest.pdf` (symlink)
3. Relancer `henallux_planning_to_ical.py --icloud --force`
4. Le filtre PAE s'adapte automatiquement
