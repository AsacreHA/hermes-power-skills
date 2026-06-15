#!/usr/bin/env python3
"""
OneDrive CLI via Microsoft Graph API.

Usage:
  onedrive.py ls /path                  List files/folders
  onedrive.py mkdir /path               Create folder
  onedrive.py mv /src /dst              Move/rename
  onedrive.py cp /src /dst              Copy
  onedrive.py rm /path                  Delete
  onedrive.py upload /local/file /dest  Upload file
  onedrive.py write /path "content"     Create text file
  onedrive.py info /path                File/folder details
  onedrive.py quota                     Storage usage
"""
import json, os, sys, time, subprocess
from urllib.request import Request, urlopen
from urllib.error import HTTPError

PASS_PATH = "onedrive/token"
TOKEN_FILE = os.path.expanduser("~/.config/onedrive_token_school.json")

def get_token_from_pass():
    """Get OAuth token — tries JSON file first, then pass."""
    # Try the JSON file first (Device Code Flow token)
    if os.path.isfile(TOKEN_FILE):
        try:
            with open(TOKEN_FILE) as f:
                return json.load(f)
        except Exception:
            pass
    
    # Fallback to pass
    r = subprocess.run(["pass", "show", PASS_PATH], capture_output=True, text=True)
    if r.returncode != 0:
        print(f"❌ Error: pass entry '{PASS_PATH}' not found.", file=sys.stderr)
        print("   See: skill_view('onedrive', 'references/token-setup.md')", file=sys.stderr)
        sys.exit(1)
    return json.loads(r.stdout.strip())

def refresh_token(token_data):
    """Refresh the access token using refresh_token."""
    if not token_data.get("refresh_token") or not token_data.get("client_id"):
        print("⚠️  No refresh_token or client_id — can't refresh. Token format:", file=sys.stderr)
        print("    Full app registration needed (see references/token-setup.md)", file=sys.stderr)
        print("    Using Graph Explorer token? Regenerate it (~60 min expiry).", file=sys.stderr)
        sys.exit(1)

    data = {
        "client_id": token_data["client_id"],
        "refresh_token": token_data["refresh_token"],
        "grant_type": "refresh_token",
        "scope": "Files.ReadWrite.All offline_access openid profile",
    }
    if token_data.get("client_secret"):
        data["client_secret"] = token_data["client_secret"]

    data_url = "&".join(f"{k}={v}" for k, v in data.items())
    req = Request(
        "https://login.microsoftonline.com/common/oauth2/v2.0/token",
        data=data_url.encode(),
        headers={"Content-Type": "application/x-www-form-urlencoded"}
    )

    try:
        resp = urlopen(req)
        new_token = json.loads(resp.read())
        token_data["access_token"] = new_token["access_token"]
        if new_token.get("refresh_token"):
            token_data["refresh_token"] = new_token["refresh_token"]
        if new_token.get("expires_in"):
            token_data["expires_at"] = time.time() + new_token["expires_in"]

        # Save back to file or pass
        raw = json.dumps(token_data)
        # Try saving to JSON file first
        try:
            token_dir = os.path.dirname(TOKEN_FILE)
            os.makedirs(token_dir, exist_ok=True)
            with open(TOKEN_FILE + ".tmp", "w") as f:
                f.write(raw)
            os.rename(TOKEN_FILE + ".tmp", TOKEN_FILE)
        except Exception:
            # Fallback to pass
            sp = subprocess.run(
                ["pass", "insert", "--multiline", PASS_PATH],
                input=raw + "\n", capture_output=True, text=True,
            )
            if sp.returncode != 0:
                print("⚠️  Warning: could not save refreshed token", file=sys.stderr)

        return token_data
    except HTTPError as e:
        print(f"❌ Token refresh failed: {e.read().decode()}", file=sys.stderr)
        print("   Regenerate token (see references/token-setup.md)", file=sys.stderr)
        sys.exit(1)

def is_token_expired(token_data):
    """Check if token is expired based on expires_at."""
    expires_at = token_data.get("expires_at", 0)
    if not expires_at:
        return False  # unknown = assume valid
    return time.time() >= expires_at - 60  # 60s buffer

def api_call(method, endpoint, data=None, token_data=None):
    """Make a Microsoft Graph API call with automatic token refresh."""
    if token_data is None:
        token_data = get_token_from_pass()

    # Auto-refresh if expired
    if is_token_expired(token_data) and token_data.get("refresh_token"):
        token_data = refresh_token(token_data)

    access_token = token_data["access_token"]
    url = f"https://graph.microsoft.com/v1.0{endpoint}"

    headers = {"Authorization": f"Bearer {access_token}"}
    if data is not None:
        body = json.dumps(data).encode()
        headers["Content-Type"] = "application/json"
    else:
        body = None

    req = Request(url, data=body, headers=headers, method=method)

    try:
        resp = urlopen(req)
        if resp.status == 204:
            return None
        return json.loads(resp.read())
    except HTTPError as e:
        error_body = e.read().decode()

        # 401 = token expired, try refresh once
        if e.code == 401:
            if not token_data.get("refresh_token"):
                print("❌ Token expired and no refresh_token available.", file=sys.stderr)
                print("   Regenerate via Graph Explorer or Azure app.", file=sys.stderr)
                sys.exit(1)
            token_data = refresh_token(token_data)
            headers["Authorization"] = f"Bearer {token_data['access_token']}"
            req = Request(url, data=body, headers=headers, method=method)
            try:
                resp = urlopen(req)
                return json.loads(resp.read()) if resp.status != 204 else None
            except HTTPError as e2:
                print(f"❌ API error after refresh: {e2.read().decode()}", file=sys.stderr)
                sys.exit(1)

        print(f"❌ API error ({e.code}): {error_body[:500]}", file=sys.stderr)
        sys.exit(1)

def cmd_ls(args, token_data):
    """List contents of a folder."""
    path = args[0] if args else "/"
    show_json = "--json" in sys.argv

    if path == "/":
        endpoint = "/me/drive/root/children"
        result = api_call("GET", endpoint, token_data=token_data)
    else:
        clean_path = path.lstrip("/")
        # URL-encode special chars: spaces, accents, etc.
        encoded_path = clean_path.replace(" ", "%20").replace("#", "%23").replace("'", "%27")
        # Properly encode non-ASCII chars (like é, è)
        from urllib.parse import quote
        encoded_path = quote(clean_path, safe="/")
        endpoint = f"/me/drive/root:/{encoded_path}:/children"
        result = api_call("GET", endpoint, token_data=token_data)
    items = []
    next_link = endpoint
    while next_link:
        result = api_call("GET", next_link, token_data=token_data)
        if "value" in result:
            items.extend(result["value"])
        next_link = result.get("@odata.nextLink", "")

    if show_json:
        print(json.dumps(items, indent=2))
        return

    if not items:
        print("(empty)")
        return

    items.sort(key=lambda x: (0 if "folder" in x else 1, x.get("name", "").lower()))

    total_size = 0
    for item in items:
        name = item.get("name", "?")
        size = item.get("size", 0)
        total_size += size
        is_folder = "folder" in item
        modified = item.get("lastModifiedDateTime", "")[:10]

        if size > 10**9:
            s = f"{size/10**9:.1f} Go"
        elif size > 10**6:
            s = f"{size/10**6:.0f} Mo"
        elif size > 10**3:
            s = f"{size/10**3:.0f} Ko"
        else:
            s = f"{size} o"

        tag = "📁" if is_folder else "📄"
        children = item.get("folder", {}).get("childCount", "")
        child_str = f"({children})" if children else ""
        print(f"  {tag} {name:40s} {s:>10s} {child_str:8s} {modified}")

    total_s = f"{total_size/10**9:.1f} Go" if total_size > 10**9 else f"{total_size/10**6:.0f} Mo"
    print(f"\n  {'─'*60}")
    print(f"  Total: {total_s} ({len(items)} items)")

def cmd_mkdir(args, token_data):
    """Create a folder."""
    from urllib.parse import quote
    path = args[0]
    name = os.path.basename(path)
    parent = os.path.dirname(path)

    if not parent or parent == "/":
        parent_endpoint = "/me/drive/root/children"
    else:
        parent_clean = parent.lstrip("/")
        parent_encoded = quote(parent_clean, safe="/")
        parent_endpoint = f"/me/drive/root:/{parent_encoded}:/children"

    folder_data = {
        "name": name,
        "folder": {},
        "@microsoft.graph.conflictBehavior": "rename"
    }

    result = api_call("POST", parent_endpoint, data=folder_data, token_data=token_data)
    print(f"✅ Created folder '{name}'")
    return result

def cmd_mv(args, token_data):
    """Move or rename a file/folder."""
    src, dst = args[0], args[1]

    from urllib.parse import quote
    src_path = src.lstrip("/")
    src_encoded = quote(src_path, safe="/")
    src_item = api_call("GET", f"/me/drive/root:/{src_encoded}", token_data=token_data)
    if not src_item:
        print(f"❌ Source not found: {src}", file=sys.stderr)
        return

    dst_name = os.path.basename(dst)
    dst_parent = os.path.dirname(dst)

    if not dst_parent or dst_parent == "/":
        parent_id = "root"
    else:
        parent_path = dst_parent.lstrip("/")
        parent_encoded = quote(parent_path, safe="/")
        parent_item = api_call("GET", f"/me/drive/root:/{parent_encoded}", token_data=token_data)
        if not parent_item:
            print(f"❌ Destination parent not found: {dst_parent}", file=sys.stderr)
            return
        parent_id = parent_item["id"]

    move_data = {
        "parentReference": {"id": parent_id},
        "name": dst_name
    }

    result = api_call("PATCH", f"/me/drive/items/{src_item['id']}",
                      data=move_data, token_data=token_data)
    print(f"✅ Moved: {src} → {dst}")
    return result

def cmd_rm(args, token_data):
    """Delete a file/folder."""
    path = args[0]
    
    from urllib.parse import quote
    clean_path = path.lstrip("/")
    encoded_path = quote(clean_path, safe="/")
    endpoint = f"/me/drive/root:/{encoded_path}"
    result = api_call("GET", endpoint, token_data=token_data)
    if not result:
        print(f"❌ Not found: {path}", file=sys.stderr)
        return

    api_call("DELETE", f"/me/drive/items/{result['id']}", token_data=token_data)
    print(f"✅ Deleted: {path}")

def cmd_upload(args, token_data):
    """Upload a file."""
    local_path, dest_folder = args[0], args[1] if len(args) > 1 else "/"

    if not os.path.exists(local_path):
        print(f"❌ Local file not found: {local_path}", file=sys.stderr)
        return

    file_name = os.path.basename(local_path)
    file_size = os.path.getsize(local_path)
    access_token = token_data["access_token"]

    dest_clean = dest_folder.lstrip("/")
    from urllib.parse import quote
    dest_encoded = quote(dest_clean, safe="/")
    file_encoded = quote(file_name, safe="")
    if not dest_encoded or dest_encoded == "/":
        upload_url = f"/me/drive/root:/{file_encoded}:/content"
    else:
        upload_url = f"/me/drive/root:/{dest_encoded}/{file_encoded}:/content"

    print(f"📤 Uploading {file_name} ({file_size:,} bytes)...")

    # Simple upload for files < 4MB
    if file_size < 4 * 1024 * 1024:
        with open(local_path, "rb") as f:
            file_content = f.read()

        req = Request(
            f"https://graph.microsoft.com/v1.0{upload_url}",
            data=file_content,
            headers={
                "Authorization": f"Bearer {access_token}",
                "Content-Type": "application/octet-stream"
            },
            method="PUT"
        )

        try:
            resp = urlopen(req)
            result = json.loads(resp.read())
            print(f"✅ Uploaded: {local_path} → {dest_folder}/{file_name}")
            return result
        except HTTPError as e:
            err = e.read().decode()
            if e.code == 401:
                token_data = refresh_token(token_data)
                req.headers["Authorization"] = f"Bearer {token_data['access_token']}"
                try:
                    resp = urlopen(req)
                    result = json.loads(resp.read())
                    print(f"✅ Uploaded: {local_path} → {dest_folder}/{file_name}")
                    return result
                except HTTPError as e2:
                    print(f"❌ Upload failed: {e2.read().decode()}", file=sys.stderr)
                    return
            print(f"❌ Upload failed: {err[:300]}", file=sys.stderr)
            return
    else:
        # Large file: create upload session, then upload in chunks
        session_url = f"https://graph.microsoft.com/v1.0{upload_url.rsplit(':',1)[0]}:/createUploadSession"
        session_req = Request(
            session_url,
            data=json.dumps({"item": {"@microsoft.graph.conflictBehavior": "rename"}}).encode(),
            headers={"Authorization": f"Bearer {access_token}", "Content-Type": "application/json"},
            method="POST"
        )
        try:
            session_resp = urlopen(session_req)
            session_data = json.loads(session_resp.read())
            result = upload_large(local_path, session_data["uploadUrl"], access_token, token_data)
            if result:
                print(f"✅ Uploaded: {local_path} → {dest_folder}/{file_name}")
            return result
        except HTTPError as e:
            err = e.read().decode()
            print(f"❌ Upload session creation failed: {err[:300]}", file=sys.stderr)
            return

def upload_large(local_path, upload_url, access_token, token_data):
    """Upload a large file (>4MB) using OneDrive resumable upload session."""
    import math
    file_size = os.path.getsize(local_path)
    chunk_size = 10 * 1024 * 1024  # 10 MiB chunks (OneDrive max is 60 MiB per chunk)
    total_chunks = math.ceil(file_size / chunk_size)

    print(f"  Large file ({file_size/1e6:.0f} MB) — using upload session ({total_chunks} chunks)...")

    with open(local_path, "rb") as f:
        for i in range(total_chunks):
            chunk_start = i * chunk_size
            chunk_end = min(chunk_start + chunk_size, file_size) - 1
            total = file_size - 1
            chunk_data = f.read(chunk_end - chunk_start + 1)

            headers = {"Content-Range": f"bytes {chunk_start}-{chunk_end}/{file_size}",
                       "Content-Type": "application/octet-stream"}
            req = Request(upload_url, data=chunk_data, headers=headers, method="PUT")

            try:
                resp = urlopen(req)
                if resp.status in (200, 201):
                    result = json.loads(resp.read())
                    print(f"  ✅ Upload complete ({file_size:,} bytes)")
                    return result
                elif resp.status == 202:
                    pass  # Chunk accepted, continue
                else:
                    result = json.loads(resp.read())
                    print(f"  Chunk {i+1}/{total_chunks} OK")
            except HTTPError as e:
                err_body = e.read().decode()
                if e.code == 401 and i == 0:
                    token_data = refresh_token(token_data)
                    access_token = token_data["access_token"]
                    req.add_header("Authorization", f"Bearer {access_token}")
                    try:
                        resp = urlopen(req)
                        continue
                    except HTTPError as e2:
                        print(f"❌ Upload failed after refresh: {e2.read().decode()}", file=sys.stderr)
                        return None
                print(f"❌ Chunk {i+1} failed: {err_body[:300]}", file=sys.stderr)
                return None

    print(f"⚠️  Upload session ended without confirmation", file=sys.stderr)
    return None

def cmd_write(args, token_data):
    """Create/overwrite a text file."""
    path, content = args[0], " ".join(args[1:])
    from urllib.parse import quote
    clean_path = quote(path.lstrip("/"), safe="/")
    access_token = token_data["access_token"]

    req = Request(
        f"https://graph.microsoft.com/v1.0/me/drive/root:/{clean_path}:/content",
        data=content.encode(),
        headers={
            "Authorization": f"Bearer {access_token}",
            "Content-Type": "text/plain"
        },
        method="PUT"
    )

    try:
        resp = urlopen(req)
        result = json.loads(resp.read())
        print(f"✅ Created: {path}")
        return result
    except HTTPError as e:
        err = e.read().decode()
        if e.code == 401:
            token_data = refresh_token(token_data)
            req.headers["Authorization"] = f"Bearer {token_data['access_token']}"
            try:
                resp = urlopen(req)
                result = json.loads(resp.read())
                print(f"✅ Created: {path}")
                return result
            except HTTPError as e2:
                print(f"❌ Failed: {e2.read().decode()}", file=sys.stderr)
                return
        print(f"❌ Failed: {err[:300]}", file=sys.stderr)

def cmd_info(args, token_data):
    """Get detailed info about a file/folder."""
    path = args[0]
    from urllib.parse import quote
    encoded = quote(path.lstrip("/"), safe="/")
    result = api_call("GET", f"/me/drive/root:/{encoded}", token_data=token_data)

    if not result:
        print(f"❌ Not found: {path}")
        return

    name = result.get("name", "?")
    size = result.get("size", 0)
    is_folder = "folder" in result
    created = result.get("createdDateTime", "")[:19]
    modified = result.get("lastModifiedDateTime", "")[:19]

    size_s = f"{size/10**9:.1f} Go" if size > 10**9 else f"{size/10**6:.0f} Mo" if size > 10**6 else f"{size/10**3:.0f} Ko" if size > 10**3 else f"{size} o"

    print(f"{'📁' if is_folder else '📄'} {name}")
    print(f"  Type: {'Folder' if is_folder else 'File'}")
    print(f"  Size: {size_s}")
    print(f"  Created: {created}")
    print(f"  Modified: {modified}")
    print(f"  ID: {result.get('id', '?')}")
    if is_folder:
        print(f"  Items: {result.get('folder', {}).get('childCount', '?')}")
    if result.get("webUrl"):
        print(f"  URL: {result['webUrl']}")
    if result.get("file", {}).get("mimeType"):
        print(f"  MIME: {result['file']['mimeType']}")

def cmd_download(args, token_data):
    """Download a file from OneDrive by path. Uses @microsoft.graph.downloadUrl to avoid 401 on /content."""
    if len(args) < 1:
        print("Usage: onedrive.py download /path/file.pdf [local_path]", file=sys.stderr)
        return

    remote = args[0]
    local = args[1] if len(args) > 1 else os.path.basename(remote)

    # Step 1: Get item metadata to obtain pre-signed downloadUrl (avoids 401)
    from urllib.parse import quote
    clean = remote.lstrip("/")
    encoded = quote(clean, safe="/")
    item = api_call("GET", f"/me/drive/root:/{encoded}", token_data=token_data)

    if not item:
        print(f"File not found: {remote}", file=sys.stderr)
        return

    download_url = item.get("@microsoft.graph.downloadUrl")
    if not download_url:
        print(f"No download URL available for: {remote}", file=sys.stderr)
        return

    # Step 2: Download via pre-signed URL (no auth needed)
    import urllib.request
    try:
        with urllib.request.urlopen(download_url) as resp:
            data = resp.read()
        os.makedirs(os.path.dirname(local) or ".", exist_ok=True)
        with open(local, "wb") as f:
            f.write(data)
        size = len(data)
        s = f"{size/1e6:.1f} MB" if size > 1e6 else f"{size/1e3:.0f} KB"
        print(f"Downloaded: {remote} -> {local} ({s})")
    except Exception as e:
        print(f"Download failed: {e}", file=sys.stderr)

def cmd_quota(args, token_data):
    """Show storage quota."""
    result = api_call("GET", "/me/drive", token_data=token_data)
    if result and "quota" in result:
        q = result["quota"]
        total = q.get("total", 0)
        used = q.get("used", 0)
        remaining = q.get("remaining", 0)
        pct = used / total * 100 if total else 0

        total_s = f"{total/10**9:.1f} Go"
        used_s = f"{used/10**9:.1f} Go"
        remaining_s = f"{remaining/10**9:.1f} Go"

        print(f"💾 OneDrive Storage")
        print(f"  Total:     {total_s}")
        print(f"  Used:      {used_s} ({pct:.1f}%)")
        print(f"  Remaining: {remaining_s}")

        bar_len = 30
        filled = int(bar_len * pct / 100)
        bar = "█" * filled + "░" * (bar_len - filled)
        print(f"  [{bar}]")

def main():
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)

    command = sys.argv[1]
    args = [a for a in sys.argv[2:] if not a.startswith("--")]

    try:
        token_data = get_token_from_pass()
    except Exception as e:
        print(f"❌ Auth error: {e}", file=sys.stderr)
        sys.exit(1)

    commands = {
        "ls": cmd_ls,
        "mkdir": cmd_mkdir,
        "mv": cmd_mv,
        "rm": cmd_rm,
        "download": cmd_download,
        "upload": cmd_upload,
        "write": cmd_write,
        "info": cmd_info,
        "quota": cmd_quota,
    }

    if command not in commands:
        print(f"❌ Unknown command: {command}", file=sys.stderr)
        print(__doc__)
        sys.exit(1)

    commands[command](args, token_data)

if __name__ == "__main__":
    main()
