"""Settings, token validation, and remote GitHub/Gitea repo listing routes."""

from pathlib import Path
from flask import Blueprint, jsonify, request

from gsm.api_utils import (
    check_github_token,
    check_gitea_token,
    check_gitea_password,
    list_gitea_repos,
    list_gitea_repos_basic_auth,
    get_last_network_error,
)
from gsm.git_utils import clone_repo
from gsm.routes.common import new_id, now_iso, storage_fn

settings_bp = Blueprint("settings", __name__)


@settings_bp.route("/api/settings", methods=["GET"])
def api_get_settings():
    settings = storage_fn("load_settings")()
    return jsonify({
        "gitea_server_url": settings.get("gitea_server_url", ""),
        "fork_path": settings.get("fork_path", ""),
        "auto_refresh_seconds": settings.get("auto_refresh_seconds", 10),
        "has_github_token": bool(storage_fn("get_token")("github_token")),
        "has_gitea_token": bool(storage_fn("get_token")("gitea_token")),
        "has_gitea_username": bool(storage_fn("get_token")("gitea_username")),
        "has_gitea_password": bool(storage_fn("get_token")("gitea_password")),
    })


@settings_bp.route("/api/settings", methods=["POST"])
def api_save_settings():
    data = request.get_json(force=True)
    settings = storage_fn("load_settings")()
    for key in ("gitea_server_url", "fork_path", "auto_refresh_seconds"):
        if key in data:
            settings[key] = data[key]
    storage_fn("save_settings")(settings)

    def _update_secret(field: str):
        val = data.get(field)
        if val is not None and val != "••••••••":
            storage_fn("set_token")(field, val.strip())

    for field in ("github_token", "gitea_token", "gitea_username", "gitea_password"):
        _update_secret(field)

    # Clear cached tokens if explicitly emptied
    if data.get("github_token") == "":
        storage_fn("set_token")("github_token", "")
    if data.get("gitea_token") == "":
        storage_fn("set_token")("gitea_token", "")
    if data.get("gitea_username") == "":
        storage_fn("set_token")("gitea_username", "")
    if data.get("gitea_password") == "":
        storage_fn("set_token")("gitea_password", "")

    return jsonify({"message": "Đã lưu cài đặt"})


@settings_bp.route("/api/settings/check-token", methods=["POST"])
def api_check_token():
    data = request.get_json(force=True)
    service = data.get("service", "")
    if service == "github":
        token = data.get("token", "")
        if not token or token == "••••••••":
            token = storage_fn("get_token")("github_token") or ""
        info = check_github_token(token)
        return jsonify({"valid": bool(info), "user": info})
    if service == "gitea":
        token = data.get("token", "")
        if not token or token == "••••••••":
            token = storage_fn("get_token")("gitea_token") or ""
        server_url = data.get("server_url") or storage_fn("load_settings")().get("gitea_server_url", "")
        if not server_url:
            return jsonify({"valid": False, "error": "Thiếu URL"})
        info = check_gitea_token(token, server_url)
        return jsonify({"valid": bool(info), "user": info})
    if service == "gitea_password":
        username = data.get("username", "")
        password = data.get("password", "")
        if not username or username == "••••••••":
            username = storage_fn("get_token")("gitea_username") or ""
        if not password or password == "••••••••":
            password = storage_fn("get_token")("gitea_password") or ""
        server_url = data.get("server_url") or storage_fn("load_settings")().get("gitea_server_url", "")
        if not server_url or not username or not password:
            return jsonify({"valid": False, "error": "Thiếu thông tin"})
        info = check_gitea_password(server_url, username, password)
        return jsonify({"valid": bool(info), "user": info})
    return jsonify({"valid": False, "error": "Unknown service"})


@settings_bp.route("/api/gitea/repos", methods=["GET"])
def api_gitea_repos():
    settings = storage_fn("load_settings")()
    server_url = settings.get("gitea_server_url", "")
    if not server_url:
        return jsonify({"error": "Chưa cấu hình Gitea server"}), 400
    token = storage_fn("get_token")("gitea_token")
    if token:
        repos = list_gitea_repos(token, server_url)
        if repos:
            return jsonify({"repos": repos, "auth_method": "token"})
        net_err = get_last_network_error()
        if net_err:
            return jsonify({"success": False, "offline": True, "repos": [], "error": f"Gitea offline/timeout: {net_err}"}), 503
    username = storage_fn("get_token")("gitea_username")
    password = storage_fn("get_token")("gitea_password")
    if username and password:
        repos = list_gitea_repos_basic_auth(server_url, username, password)
        if repos:
            return jsonify({"repos": repos, "auth_method": "basic"})
        net_err = get_last_network_error()
        if net_err:
            return jsonify({"success": False, "offline": True, "repos": [], "error": f"Gitea offline/timeout: {net_err}"}), 503
    repos = list_gitea_repos("", server_url)
    if repos:
        return jsonify({"repos": repos, "auth_method": "none"})
    net_err = get_last_network_error()
    if net_err:
        return jsonify({"success": False, "offline": True, "repos": [], "error": f"Gitea offline/timeout: {net_err}"}), 503
    return jsonify({"error": "Không thể kết nối Gitea"}), 400


@settings_bp.route("/api/gitea/repos/import", methods=["POST"])
def api_gitea_import_repo():
    data = request.get_json(force=True)
    clone_url = data.get("clone_url", "")
    target_dir = data.get("target_dir", "")
    if not clone_url or not target_dir:
        return jsonify({"error": "Thiếu thông tin"}), 400
    try:
        lines = clone_repo(clone_url, target_dir)
    except RuntimeError as e:
        return jsonify({"error": str(e)}), 500
    name = Path(target_dir).name
    project = {
        "id": new_id(),
        "name": name,
        "path": target_dir,
        "github_remote": "",
        "gitea_remote": clone_url,
        "created_at": now_iso(),
    }
    projects = storage_fn("load_projects")()
    projects.append(project)
    storage_fn("save_projects")(projects)
    return jsonify({"project": project, "lines": lines}), 201


@settings_bp.route("/api/github/repos", methods=["GET"])
def api_github_repos():
    import app as _app

    token = storage_fn("get_token")("github_token")
    if not token:
        return jsonify({"error": "Chưa cấu hình GitHub token"}), 400
    repos = _app.list_github_repos(token)
    net_err = get_last_network_error()
    if not repos and net_err:
        return jsonify({"success": False, "offline": True, "repos": [], "error": f"GitHub offline/timeout: {net_err}"}), 503
    return jsonify({"repos": repos})


@settings_bp.route("/api/github/repos/import", methods=["POST"])
def api_github_import_repo():
    data = request.get_json(force=True)
    clone_url = data.get("clone_url", "")
    target_dir = data.get("target_dir", "")
    if not clone_url or not target_dir:
        return jsonify({"error": "Thiếu thông tin"}), 400
    try:
        lines = clone_repo(clone_url, target_dir)
    except RuntimeError as e:
        return jsonify({"error": str(e)}), 500
    name = Path(target_dir).name
    project = {
        "id": new_id(),
        "name": name,
        "path": target_dir,
        "github_remote": clone_url,
        "gitea_remote": "",
        "created_at": now_iso(),
    }
    projects = storage_fn("load_projects")()
    projects.append(project)
    storage_fn("save_projects")(projects)
    return jsonify({"project": project, "lines": lines}), 201
