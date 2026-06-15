# Hermes Power Skills

Custom skills for [Hermes Agent](https://github.com/NousResearch/hermes-agent) — battle-tested automation for email, cloud storage, university portals, and Microsoft 365.

## What's inside

| Skill | What it does |
|---|---|
| **icloud-email** | Full iCloud email management via Himalaya CLI + CalDAV — read, send, search, cleanup, calendars, reminders. Supports multi-account (iCloud + Outlook). |
| **onedrive** | Microsoft Graph API CLI — ls, mkdir, mv, rm, upload, download, quota. Multi-account (personal + school/org), device code flow, large file uploads, cross-account transfers. |
| **henallux-portail** | University student portal automation — Keycloak/SAML auth, course planning (iCal sync), Moodle integration, document downloads, grade reports. |
| **microsoft-365** | Microsoft 365 via Composio CLI + MCP — Outlook, OneDrive, Teams for school and personal accounts. OAuth flow, MFA tenants, admin approval workflows. |

## Why these exist

These solve real problems that no off-the-shelf tool handles:
- iCloud IMAP on Linux without a Mac
- OneDrive headless on a VPS with permanent tokens
- Belgian university portals with Keycloak/SAML auth
- Microsoft 365 tenants with MFA and admin consent

## Installation

```bash
# Clone into your Hermes skills directory
git clone https://github.com/YOUR_USERNAME/hermes-power-skills.git
cp -r hermes-power-skills/* ~/.hermes/skills/
```

Each skill has its own prerequisites documented in the SKILL.md frontmatter.

## Disclaimer

These skills were built for a specific environment. You'll need to adapt paths, credentials, and endpoints to your own setup. All sensitive data has been replaced with placeholders.
