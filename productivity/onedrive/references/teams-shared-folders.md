# Teams Shared Folders in OneDrive — API Limitations & Workaround

## Summary

Folders shared from Microsoft Teams that appear as shortcuts in OneDrive are **invisible to the standard Graph API children/delta endpoints**. However, they CAN be accessed programmatically by going through the SharePoint site's drive.

## Two-tier access pattern

1. **Discover the shortcut's target** via SharePoint REST API (NOT Graph API)
2. **Access the target** via Graph API's `/sites/{site_id}/drives` endpoint

## Step 1: Get SharePoint token

The Graph API token does NOT work for SharePoint REST API. Need a token scoped to SharePoint:

```python
from urllib.parse import urlencode
from urllib.request import Request, urlopen
import json

with open("~/.config/onedrive_token_school.json") as f:
    t = json.load(f)

data = urlencode({
    "grant_type": "refresh_token",
    "refresh_token": t["refresh_token"],
    "client_id": t["client_id"],
    "scope": "https://henallux-my.sharepoint.com/.default"  # SharePoint URL
}).encode()

req = Request("https://login.microsoftonline.com/common/oauth2/v2.0/token", data=data, method="POST")
req.add_header("Content-Type", "application/x-www-form-urlencoded")
spo_token = json.loads(urlopen(req).read())["access_token"]
```

## Step 2: Discover shortcut target via SharePoint REST

Teams shortcuts appear as 0-byte files in SharePoint REST listings. Their target is stored in `ListItemAllFields → A2ODExtendedMetadata`:

```python
from urllib.parse import quote

base = "https://henallux-my.sharepoint.com/personal/etuXXXXX_henallux_be/_api"
path = quote("/personal/etuXXXXX_henallux_be/Documents/Cours/B2/Projet/Mon Dossier Teams", safe="/")

# Get the shortcut's metadata
url = f"{base}/web/GetFileByServerRelativeUrl('{path}')/ListItemAllFields"
req = Request(url)
req.add_header("Authorization", f"Bearer {spo_token}")
req.add_header("Accept", "application/json;odata=verbose")
fields = json.loads(urlopen(req).read())["d"]

# Extract the target info from extended metadata
meta = json.loads(fields["A2ODExtendedMetadata"])
# meta["rist"]  → SharePoint site name (e.g., "Etu CC-EM-B2-EM246 Gestion de projet")
# meta["risu"]  → Site URL (e.g., "https://henallux.sharepoint.com/sites/etu.cc.em.b2.em246")
# meta["riwrlu"] → Document library name (e.g., "Documents partages")
# meta["ripi"]  → Source type (e.g., "Team.Channel")
```

Key metadata fields:
- `risu` — SharePoint site URL
- `riwrlu` — Document library display name
- `vti_a2od_remoteitemsiteid` — Site ID (UUID)
- `vti_a2od_remoteitemwebid` — Web ID (UUID)  
- `vti_a2od_remoteitemlistid` — List ID (UUID)
- `vti_a2od_remoteitemuniqueid` — Item unique ID
- `vti_a2od_ismountpoint` — "True" confirms it's a mount point

## Step 3: Access the Teams site's drive via Graph API

With the site ID extracted from metadata, use the regular Graph API token to access the site's document library:

```python
site_id = "d1f41e8f-18da-4363-b392-6b9dff642e1c"

# Get all drives on the site
url = f"https://graph.microsoft.com/v1.0/sites/{site_id}/drives"
req = Request(url)
req.add_header("Authorization", f"Bearer {graph_token}")
drives = json.loads(urlopen(req).read()).get("value", [])

# Find the target document library
doc_drive = [d for d in drives if d["name"] in ["Documents", "Documents partages"]][0]
drive_id = doc_drive["id"]

# Now use standard drive operations:
url = f"https://graph.microsoft.com/v1.0/drives/{drive_id}/root:/chemin/vers/dossier:/children"
req = Request(url)
req.add_header("Authorization", f"Bearer {graph_token}")
items = json.loads(urlopen(req).read()).get("value", [])
```

## Step 4: Full navigation example

```python
# Navigate to the Teams folder
drive_id = "b!jx700doYY0Ozkmud_2QuHPINDfzRcS1Jo5VWhIJu6m7o4r9ULex2QbQccmXIHcOf"
path = quote("Gestion administrative/Fiches Techniques/électricité - automatisme", safe="/")

url = f"https://graph.microsoft.com/v1.0/drives/{drive_id}/root:/{path}:/children?$top=200"
req = Request(url)
req.add_header("Authorization", f"Bearer {graph_token}")
items = json.loads(urlopen(req).read()).get("value", [])
```

## What still doesn't work

| Operation | Result |
|-----------|--------|
| `GET /me/drive/root:/.../children` | Does NOT list Teams shortcuts |
| `GET /me/drive/items/{id}/children` | Does NOT list them |
| `GET /me/drive/.../delta` | Does NOT show Teams items |
| `GET /shares/{encoded}` | 400 Bad Request |
| `GET /me/drive/sharedWithMe` | Does NOT include Teams shortcuts |
| `mkdir` with shortcut name in user OneDrive | 409 Conflict |
| Upload to Teams shortcut path in user OneDrive | 404 Not Found |
| `conflictBehavior: replace` on shortcut name | Creates 0-byte file, breaks the shortcut |

## What works

| Operation | Result |
|-----------|--------|
| **SharePoint REST `GetFileByServerRelativeUrl`** | ✅ Discovers shortcut metadata + target |
| **Graph API `/sites/{site_id}/drives`** | ✅ Lists the site's document libraries |
| **Graph API `/drives/{drive_id}/root:/...`** | ✅ Full CRUD on the actual Teams files |
| **OneDrive Web UI** | ✅ Full access |

## Date Tested

2026-06-13 — Hénallux school tenant (Entra ID Education), Teams site `etu.cc.em.b2.em246`
