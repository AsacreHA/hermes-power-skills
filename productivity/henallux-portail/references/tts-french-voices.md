# Voix françaises disponibles pour Edge TTS

Provider par défaut dans Hermes : `edge` (Microsoft Edge TTS, gratuit).

## Problème

La voix Edge par défaut (`en-US-*`) lit le texte français avec un accent anglais.

## Solution

Configurer explicitement une voix française :

```bash
# Voix belge (recommandée pour Antoine)
hermes config set tts.edge.voice fr-BE-CharlineNeural

# Voix France
hermes config set tts.edge.voice fr-FR-HenriNeural
```

## Liste complète des voix françaises

| ShortName | Locale | FriendlyName |
|-----------|--------|-------------|
| `fr-BE-CharlineNeural` | fr-BE | Charline (Belgique) — voix féminine naturelle |
| `fr-BE-GerardNeural` | fr-BE | Gerard (Belgique) — voix masculine |
| `fr-CA-AntoineNeural` | fr-CA | Antoine (Canada) — voix masculine |
| `fr-CA-JeanNeural` | fr-CA | Jean (Canada) — voix masculine |
| `fr-CA-SylvieNeural` | fr-CA | Sylvie (Canada) — voix féminine |
| `fr-CA-ThierryNeural` | fr-CA | Thierry (Canada) — voix masculine |
| `fr-FR-DeniseNeural` | fr-FR | Denise (France) — voix féminine |
| `fr-FR-EloiseNeural` | fr-FR | Éloise (France) — voix féminine |
| `fr-FR-HenriNeural` | fr-FR | Henri (France) — voix masculine |
| `fr-FR-VivienneMultilingualNeural` | fr-FR | Vivienne Multilingual (France) |
| `fr-FR-RemyMultilingualNeural` | fr-FR | Rémy Multilingual (France) |
| `fr-CH-ArianeNeural` | fr-CH | Ariane (Suisse) — voix féminine |
| `fr-CH-FabriceNeural` | fr-CH | Fabrice (Suisse) — voix masculine |

## ElevenLabs (qualité supérieure)

Quand Edge ne suffit pas :

```bash
# 1. Ajouter la clé API dans ~/.hermes/.env
# ELEVENLABS_API_KEY=sk_...

# 2. Basculer le provider
hermes config set tts.provider elevenlabs
```

ElevenLabs a un free tier (10 000 caractères/mois).
