import threading
import requests
from typing import Optional, Any

_net_state = threading.local()


def _set_last_network_error(err: Optional[str]) -> None:
    _net_state.last_error = err


def get_last_network_error() -> Optional[str]:
    return getattr(_net_state, "last_error", None)


def check_github_token(token: str) -> Optional[dict]:
    try:
        resp = requests.get(
            "https://api.github.com/user",
            headers={"Authorization": f"Bearer {token}", "Accept": "application/vnd.github.v3+json"},
            timeout=10,
        )
        if resp.status_code == 200:
            data = resp.json()
            return {"username": data.get("login"), "name": data.get("name")}
        return None
    except requests.RequestException:
        return None


def check_gitea_token(token: str, server_url: str) -> Optional[dict]:
    server_url = server_url.rstrip("/")
    try:
        resp = requests.get(
            f"{server_url}/api/v1/user",
            headers={"Authorization": f"token {token}"},
            timeout=10,
        )
        if resp.status_code == 200:
            data = resp.json()
            return {"username": data.get("login"), "name": data.get("full_name")}
        return None
    except requests.RequestException:
        return None


def check_gitea_password(server_url: str, username: str, password: str) -> Optional[dict]:
    server_url = server_url.rstrip("/")
    try:
        resp = requests.get(
            f"{server_url}/api/v1/user",
            auth=(username, password),
            timeout=10,
        )
        if resp.status_code == 200:
            data = resp.json()
            return {"username": data.get("login"), "name": data.get("full_name")}
        return None
    except requests.RequestException:
        return None


def create_github_repo(token: str, name: str, description: str = "", private: bool = False, auto_init: bool = True) -> Optional[str]:
    import re
    clean_name = re.sub(r"[^\w.-]+", "-", name.strip()).strip("-.")
    if not clean_name:
        clean_name = "repo"
    try:
        resp = requests.post(
            "https://api.github.com/user/repos",
            headers={"Authorization": f"Bearer {token}", "Accept": "application/vnd.github.v3+json"},
            json={"name": clean_name, "description": description, "private": private, "auto_init": auto_init},
            timeout=15,
        )
        if resp.status_code in (200, 201):
            return resp.json().get("clone_url")

        # If repo already exists on GitHub (HTTP 422), retrieve its clone URL to link
        if resp.status_code == 422:
            try:
                user_res = requests.get(
                    "https://api.github.com/user",
                    headers={"Authorization": f"Bearer {token}", "Accept": "application/vnd.github.v3+json"},
                    timeout=10,
                )
                if user_res.status_code == 200:
                    username = user_res.json().get("login")
                    if username:
                        repo_res = requests.get(
                            f"https://api.github.com/repos/{username}/{clean_name}",
                            headers={"Authorization": f"Bearer {token}", "Accept": "application/vnd.github.v3+json"},
                            timeout=10,
                        )
                        if repo_res.status_code == 200:
                            return repo_res.json().get("clone_url")
            except Exception:
                pass
        return None
    except requests.RequestException:
        return None


def create_gitea_repo(token: str, server_url: str, name: str, description: str = "", private: bool = False, auto_init: bool = True) -> Optional[str]:
    import re
    clean_name = re.sub(r"[^\w.-]+", "-", name.strip()).strip("-.")
    if not clean_name:
        clean_name = "repo"
    server_url = server_url.rstrip("/")
    try:
        resp = requests.post(
            f"{server_url}/api/v1/user/repos",
            headers={"Authorization": f"token {token}"},
            json={"name": clean_name, "description": description, "private": private, "auto_init": auto_init},
            timeout=15,
        )
        if resp.status_code in (200, 201):
            return resp.json().get("clone_url")

        # If repo already exists on Gitea (HTTP 409 or 422), retrieve its clone URL
        if resp.status_code in (409, 422):
            try:
                user_res = requests.get(
                    f"{server_url}/api/v1/user",
                    headers={"Authorization": f"token {token}"},
                    timeout=10,
                )
                if user_res.status_code == 200:
                    username = user_res.json().get("username") or user_res.json().get("login")
                    if username:
                        repo_res = requests.get(
                            f"{server_url}/api/v1/repos/{username}/{clean_name}",
                            headers={"Authorization": f"token {token}"},
                            timeout=10,
                        )
                        if repo_res.status_code == 200:
                            return repo_res.json().get("clone_url")
            except Exception:
                pass
        return None
    except requests.RequestException:
        return None


def list_gitea_repos(token: str, server_url: str) -> list[dict]:
    _set_last_network_error(None)
    server_url = server_url.rstrip("/")
    try:
        resp = requests.get(
            f"{server_url}/api/v1/user/repos",
            headers={"Authorization": f"token {token}"},
            params={"limit": 100},
            timeout=5,
        )
        if resp.status_code == 200:
            repos = resp.json()
            return [{"id": r.get("id"), "name": r.get("name"), "full_name": r.get("full_name"),
                     "description": r.get("description", ""), "clone_url": r.get("clone_url"),
                     "ssh_url": r.get("ssh_url"), "private": r.get("private", False),
                     "default_branch": r.get("default_branch", "main"), "updated_at": r.get("updated_at")} for r in repos]
        return []
    except requests.RequestException as e:
        _set_last_network_error(str(e))
        return []


def list_gitea_repos_basic_auth(server_url: str, username: str, password: str) -> list[dict]:
    _set_last_network_error(None)
    server_url = server_url.rstrip("/")
    try:
        resp = requests.get(
            f"{server_url}/api/v1/user/repos",
            auth=(username, password),
            params={"limit": 100},
            timeout=5,
        )
        if resp.status_code == 200:
            repos = resp.json()
            return [{"id": r.get("id"), "name": r.get("name"), "full_name": r.get("full_name"),
                     "description": r.get("description", ""), "clone_url": r.get("clone_url"),
                     "ssh_url": r.get("ssh_url"), "private": r.get("private", False),
                     "default_branch": r.get("default_branch", "main"), "updated_at": r.get("updated_at")} for r in repos]
        return []
    except requests.RequestException as e:
        _set_last_network_error(str(e))
        return []


def list_github_repos(token: str) -> list[dict]:
    _set_last_network_error(None)
    try:
        resp = requests.get(
            "https://api.github.com/user/repos",
            headers={"Authorization": f"Bearer {token}", "Accept": "application/vnd.github.v3+json"},
            params={"per_page": 100, "sort": "updated"},
            timeout=5,
        )
        if resp.status_code == 200:
            repos = resp.json()
            return [{"id": r.get("id"), "name": r.get("name"), "full_name": r.get("full_name"),
                     "description": r.get("description", "") or "", "clone_url": r.get("clone_url"),
                     "ssh_url": r.get("ssh_url"), "private": r.get("private", False),
                     "default_branch": r.get("default_branch", "main"), "updated_at": r.get("updated_at")} for r in repos]
        return []
    except requests.RequestException as e:
        _set_last_network_error(str(e))
        return []


def _get_gitea_auth_kwargs(auth: Any) -> dict:
    """Helper to return either auth=(user, pass) or headers={'Authorization': 'token ...'}."""
    if isinstance(auth, tuple) and len(auth) == 2 and auth[0]:
        return {"auth": auth}
    if isinstance(auth, str) and auth.strip():
        return {"headers": {"Authorization": f"token {auth.strip()}"}}
    return {}


def get_gitea_release_by_tag(auth: Any, server_url: str, owner: str, repo: str, tag_name: str) -> Optional[dict]:
    """Get existing release on Gitea by tag name."""
    server_url = server_url.rstrip("/")
    kw = _get_gitea_auth_kwargs(auth)
    try:
        resp = requests.get(
            f"{server_url}/api/v1/repos/{owner}/{repo}/releases/tags/{tag_name}",
            timeout=15,
            **kw
        )
        if resp.status_code == 200:
            return resp.json()
        return None
    except requests.RequestException:
        return None


def create_gitea_release(auth: Any, server_url: str, owner: str, repo: str,
                         tag_name: str, name: str = "", body: str = "",
                         draft: bool = False, prerelease: bool = False) -> Optional[dict]:
    """Create a Release on Gitea via API, fallback to existing if present."""
    server_url = server_url.rstrip("/")
    kw = _get_gitea_auth_kwargs(auth)
    try:
        resp = requests.post(
            f"{server_url}/api/v1/repos/{owner}/{repo}/releases",
            json={
                "tag_name": tag_name,
                "name": name or tag_name,
                "body": body,
                "draft": draft,
                "prerelease": prerelease,
            },
            timeout=15,
            **kw
        )
        if resp.status_code in (200, 201):
            return resp.json()
        # Fallback to fetch existing release if tag already exists
        return get_gitea_release_by_tag(auth, server_url, owner, repo, tag_name)
    except requests.RequestException:
        return get_gitea_release_by_tag(auth, server_url, owner, repo, tag_name)


def upload_gitea_asset(auth: Any, server_url: str, owner: str, repo: str, release_id: int, file_path: str, custom_name: Optional[str] = None) -> tuple[Optional[dict], Optional[str]]:
    """Upload asset file to Gitea Release, replacing existing asset if present."""
    import os
    server_url = server_url.rstrip("/")
    filename = custom_name or os.path.basename(file_path)
    kw = _get_gitea_auth_kwargs(auth)
    
    # 1. Delete existing asset with same filename if present
    try:
        get_assets_resp = requests.get(
            f"{server_url}/api/v1/repos/{owner}/{repo}/releases/{release_id}/assets",
            timeout=15,
            **kw
        )
        if get_assets_resp.status_code == 200:
            for asset in get_assets_resp.json():
                if asset.get("name") == filename:
                    asset_id = asset.get("id")
                    requests.delete(
                        f"{server_url}/api/v1/repos/{owner}/{repo}/releases/{release_id}/assets/{asset_id}",
                        timeout=15,
                        **kw
                    )
    except Exception:
        pass

    # 2. Upload asset file
    try:
        with open(file_path, "rb") as f:
            files = {"attachment": (filename, f, "application/octet-stream")}
            resp = requests.post(
                f"{server_url}/api/v1/repos/{owner}/{repo}/releases/{release_id}/assets?name={filename}",
                files=files,
                timeout=180,
                **kw
            )
            if resp.status_code in (200, 201):
                return resp.json(), None
            return None, f"HTTP {resp.status_code}: {resp.text[:150]}"
    except Exception as e:
        return None, str(e)


def get_github_release_by_tag(token: str, owner: str, repo: str, tag_name: str) -> Optional[dict]:
    """Get existing release on GitHub by tag name."""
    try:
        resp = requests.get(
            f"https://api.github.com/repos/{owner}/{repo}/releases/tags/{tag_name}",
            headers={"Authorization": f"Bearer {token}", "Accept": "application/vnd.github.v3+json"},
            timeout=15,
        )
        if resp.status_code == 200:
            return resp.json()
        return None
    except requests.RequestException:
        return None


def create_github_release(token: str, owner: str, repo: str, tag_name: str, name: str = "", body: str = "") -> Optional[dict]:
    """Create a Release on GitHub via API, fallback to existing if present."""
    try:
        resp = requests.post(
            f"https://api.github.com/repos/{owner}/{repo}/releases",
            headers={"Authorization": f"Bearer {token}", "Accept": "application/vnd.github.v3+json"},
            json={"tag_name": tag_name, "name": name or tag_name, "body": body},
            timeout=15,
        )
        if resp.status_code in (200, 201):
            return resp.json()
        return get_github_release_by_tag(token, owner, repo, tag_name)
    except requests.RequestException:
        return get_github_release_by_tag(token, owner, repo, tag_name)


def upload_github_asset(token: str, owner: str, repo: str, release_id: int, file_path: str, custom_name: Optional[str] = None) -> tuple[Optional[dict], Optional[str]]:
    """Upload asset file to GitHub Release, replacing existing asset if present."""
    import os
    filename = custom_name or os.path.basename(file_path)

    # 1. Delete existing asset with same filename if present
    try:
        get_assets_resp = requests.get(
            f"https://api.github.com/repos/{owner}/{repo}/releases/{release_id}/assets",
            headers={"Authorization": f"Bearer {token}", "Accept": "application/vnd.github.v3+json"},
            timeout=15,
        )
        if get_assets_resp.status_code == 200:
            for asset in get_assets_resp.json():
                if asset.get("name") == filename:
                    asset_id = asset.get("id")
                    requests.delete(
                        f"https://api.github.com/repos/{owner}/{repo}/releases/assets/{asset_id}",
                        headers={"Authorization": f"Bearer {token}", "Accept": "application/vnd.github.v3+json"},
                        timeout=15,
                    )
    except Exception:
        pass

    # 2. Upload asset file
    try:
        with open(file_path, "rb") as f:
            data = f.read()
        resp = requests.post(
            f"https://uploads.github.com/repos/{owner}/{repo}/releases/{release_id}/assets?name={filename}",
            headers={
                "Authorization": f"Bearer {token}",
                "Content-Type": "application/octet-stream",
                "Accept": "application/vnd.github.v3+json"
            },
            data=data,
            timeout=180,
        )
        if resp.status_code in (200, 201):
            return resp.json(), None
        return None, f"HTTP {resp.status_code}: {resp.text[:150]}"
    except Exception as e:
        return None, str(e)


def parse_github_repo_url(url: str) -> tuple[str, str]:
    """Parse owner and repo name from GitHub URL (HTTPS or SSH format)."""
    if not url:
        return "", ""
    clean = url.strip().rstrip("/").removesuffix(".git")
    if ":" in clean and not clean.startswith("http://") and not clean.startswith("https://"):
        clean = clean.split(":")[-1]
    parts = [p for p in clean.split("/") if p]
    if len(parts) >= 2:
        return parts[-2], parts[-1]
    return "", ""


def upload_or_update_github_file(
    token: str,
    owner: str,
    repo: str,
    path_in_repo: str,
    local_file_path: str,
    commit_message: str = "docs: update web index.html",
    branch: Optional[str] = None
) -> tuple[bool, Optional[str]]:
    """
    Tải lên hoặc cập nhật một file lên GitHub repository qua GitHub Contents API.
    Tự động kiểm tra SHA để cập nhật đè (update) nếu file đã tồn tại.
    """
    import base64
    import os
    if not os.path.exists(local_file_path):
        return False, f"File cục bộ không tồn tại: {local_file_path}"

    headers = {
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github.v3+json"
    }
    clean_path = path_in_repo.lstrip("/")
    api_url = f"https://api.github.com/repos/{owner}/{repo}/contents/{clean_path}"
    params = {}
    if branch:
        params["ref"] = branch

    # 1. Kiểm tra xem file đã tồn tại trên repo chưa để lấy SHA
    current_sha = None
    try:
        get_resp = requests.get(api_url, headers=headers, params=params, timeout=15)
        if get_resp.status_code == 200:
            current_sha = get_resp.json().get("sha")
    except Exception:
        pass

    # 2. Đọc file cục bộ và encode base64
    try:
        with open(local_file_path, "rb") as f:
            content_bytes = f.read()
        content_b64 = base64.b64encode(content_bytes).decode("utf-8")
    except Exception as e:
        return False, f"Lỗi đọc file: {e}"

    # 3. Gửi request PUT để tạo mới hoặc cập nhật file
    payload = {
        "message": commit_message,
        "content": content_b64
    }
    if current_sha:
        payload["sha"] = current_sha
    if branch:
        payload["branch"] = branch

    try:
        put_resp = requests.put(api_url, headers=headers, json=payload, timeout=30)
        if put_resp.status_code in (200, 201):
            return True, None
        return False, f"HTTP {put_resp.status_code}: {put_resp.text[:200]}"
    except Exception as e:
        return False, str(e)

