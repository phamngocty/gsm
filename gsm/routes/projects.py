"""Project management, remote creation, multi-push, and file reveal routes."""

import os
import re
import shutil
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from flask import Blueprint, jsonify, request

from gsm.api_utils import create_gitea_repo, create_github_repo
from gsm.git_utils import (
    clone_repo,
    git_push,
    git_remote_list,
    git_set_or_add_remote,
    is_git_repo,
    open_in_fork,
    setup_multi_push,
)
from gsm.routes.common import cached_status, find_project, new_id, now_iso, storage_fn

projects_bp = Blueprint("projects", __name__)


@projects_bp.route("/api/projects", methods=["GET"])
def api_list_projects():
    projects = storage_fn("load_projects")()
    if projects:
        with ThreadPoolExecutor(max_workers=min(8, len(projects))) as pool:
            summaries = list(pool.map(cached_status, projects))
        for p, summary in zip(projects, summaries):
            p["status_summary"] = summary
    return jsonify(projects)


@projects_bp.route("/api/projects", methods=["POST"])
def api_create_project():
    data = request.get_json(force=True)
    if not data:
        return jsonify({"error": "Empty body"}), 400

    clone_url = data.get("clone_url")
    local_path = data.get("_local_path", data.get("target_dir", ""))

    # Add existing local directory
    if local_path and not clone_url:
        existing = storage_fn("load_projects")()
        for p in existing:
            if os.path.abspath(p.get("path", "")) == os.path.abspath(local_path):
                return jsonify({"error": "Dự án đã tồn tại"}), 409
        name = os.path.basename(os.path.normpath(local_path))
        project = {
            "id": new_id(),
            "name": name,
            "path": os.path.normpath(local_path),
            "github_remote": "",
            "gitea_remote": "",
            "created_at": now_iso(),
        }
        projects = storage_fn("load_projects")()
        projects.append(project)
        storage_fn("save_projects")(projects)
        return jsonify({"project": project, "lines": []}), 201

    if clone_url:
        target_dir = data.get("target_dir", "")
        if not target_dir:
            return jsonify({"error": "Thiếu thư mục đích"}), 400
        try:
            lines = clone_repo(clone_url, target_dir)
        except RuntimeError as e:
            return jsonify({"error": str(e)}), 500
        name = Path(target_dir).name
        project = {
            "id": new_id(),
            "name": name,
            "path": target_dir,
            "github_remote": clone_url if "github" in clone_url.lower() else "",
            "gitea_remote": clone_url if "gitea" in clone_url.lower() else "",
            "created_at": now_iso(),
        }
        projects = storage_fn("load_projects")()
        projects.append(project)
        storage_fn("save_projects")(projects)
        return jsonify({"project": project, "lines": lines}), 201

    # Create new repo
    name = data.get("name", "").strip()
    if not name:
        return jsonify({"error": "Thiếu tên repo"}), 400
    description = data.get("description", "")
    private = data.get("private", False)
    create_github = data.get("github", True)
    create_gitea = data.get("gitea", True)
    target_dir = data.get("target_dir", "")
    if not target_dir:
        return jsonify({"error": "Thiếu thư mục đích"}), 400
    full_path = os.path.join(target_dir, name)
    if os.path.exists(full_path):
        return jsonify({"error": f"{full_path} đã tồn tại"}), 409

    settings = storage_fn("load_settings")()
    github_token = storage_fn("get_token")("github_token")
    gitea_token = storage_fn("get_token")("gitea_token")
    gitea_server = settings.get("gitea_server_url", "")
    github_url = None
    gitea_url = None
    errors = []

    if create_github:
        if not github_token:
            errors.append("Chưa cấu hình GitHub token")
        else:
            github_url = create_github_repo(github_token, name, description, private)
            if not github_url:
                errors.append("Tạo GitHub repo thất bại")
    if create_gitea:
        if not gitea_token or not gitea_server:
            errors.append("Chưa cấu hình Gitea")
        else:
            gitea_url = create_gitea_repo(gitea_token, gitea_server, name, description, private)
            if not gitea_url:
                errors.append("Tạo Gitea repo thất bại")
    if not github_url and not gitea_url:
        return jsonify({"error": "; ".join(errors) if errors else "Không thể tạo repo"}), 400

    clone_from = github_url or gitea_url
    try:
        lines = clone_repo(clone_from, full_path)
    except RuntimeError as e:
        return jsonify({"error": f"Clone thất bại: {str(e)}"}), 500

    try:
        if github_url and gitea_url:
            setup_multi_push(full_path, github_url, gitea_url)
        elif github_url:
            git_set_or_add_remote(full_path, "origin", github_url)
        elif gitea_url:
            git_set_or_add_remote(full_path, "origin", gitea_url)
    except Exception:
        pass

    project = {
        "id": new_id(),
        "name": name,
        "path": full_path,
        "github_remote": github_url or "",
        "gitea_remote": gitea_url or "",
        "created_at": now_iso(),
    }
    projects = storage_fn("load_projects")()
    projects.append(project)
    storage_fn("save_projects")(projects)
    return jsonify({"project": project, "lines": lines}), 201


@projects_bp.route("/api/projects/<project_id>", methods=["DELETE"])
def api_delete_project(project_id):
    data = request.get_json(silent=True) or {}
    remove_local = data.get("remove_local", False)
    projects = storage_fn("load_projects")()
    idx = None
    for i, p in enumerate(projects):
        if p["id"] == project_id:
            idx = i
            break
    if idx is None:
        return jsonify({"error": "Không tìm thấy"}), 404
    project = projects.pop(idx)
    storage_fn("save_projects")(projects)
    if remove_local:
        p = project.get("path", "")
        if p and os.path.isdir(p):
            shutil.rmtree(p, ignore_errors=True)
    return jsonify({"message": "Đã xóa"})


@projects_bp.route("/api/projects/<project_id>/open", methods=["POST"])
def api_project_open(project_id):
    project = find_project(project_id)
    if not project:
        return jsonify({"error": "Không tìm thấy"}), 404
    settings = storage_fn("load_settings")()
    fork_path = settings.get("fork_path", "")
    if not fork_path or not os.path.isfile(fork_path):
        return jsonify({"error": "Chưa cấu hình Fork"}), 400
    path = project.get("path", "")
    if not path or not os.path.isdir(path):
        return jsonify({"error": "Thư mục không tồn tại"}), 404
    try:
        open_in_fork(fork_path, path)
        return jsonify({"message": "Đã mở trong Fork"})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@projects_bp.route("/api/projects/<project_id>/setup-multipush", methods=["POST"])
def api_setup_multipush(project_id):
    project = find_project(project_id)
    if not project:
        return jsonify({"error": "Không tìm thấy"}), 404
    github_url = project.get("github_remote", "")
    gitea_url = project.get("gitea_remote", "")
    if not github_url or not gitea_url:
        return jsonify({"error": "Thiếu remote URL"}), 400
    try:
        lines = setup_multi_push(project["path"], github_url, gitea_url)
        return jsonify({"message": "OK", "lines": lines})
    except RuntimeError as e:
        return jsonify({"error": str(e)}), 500


@projects_bp.route("/api/projects/<project_id>/push-all", methods=["POST"])
def api_push_all(project_id):
    import app as _app

    project = find_project(project_id)
    if not project:
        return jsonify({"error": "Không tìm thấy"}), 404
    path = project.get("path", "")
    if not path or not os.path.isdir(path):
        return jsonify({"error": "Thư mục không tồn tại"}), 400
    if not _app.is_git_repo(path):
        return jsonify({"error": "Chưa phải git repo"}), 400

    github_url = project.get("github_remote", "")
    gitea_url = project.get("gitea_remote", "")
    if not github_url or not gitea_url:
        existing_remotes = _app.git_remote_list(path)
        for rm in existing_remotes:
            u = rm.get("url", "")
            if "github.com" in u and not github_url:
                github_url = u
            elif ("gitea" in u or ":3002" in u or "nas152" in u) and not gitea_url:
                gitea_url = u

    if github_url and gitea_url:
        try:
            setup_multi_push(path, github_url, gitea_url)
        except Exception as e_mp:
            _app.log.warning(f"setup_multi_push error in push_all: {e_mp}")

    data = request.get_json(silent=True) or {}
    force = data.get("force", False)
    res = _app.git_push_all(path, force=force)
    return jsonify(res), (200 if res.get("success") else 400)


@projects_bp.route("/api/projects/<project_id>/create-remote", methods=["POST"])
def api_create_remote(project_id):
    import app as _app

    project = find_project(project_id)
    if not project:
        return jsonify({"error": "Không tìm thấy"}), 404
    path = project.get("path", "")
    if not path or not os.path.isdir(path):
        return jsonify({"error": "Thư mục không tồn tại"}), 400
    if not is_git_repo(path):
        return jsonify({"error": "Chưa phải git repo"}), 400
    data = request.get_json(force=True) or {}
    platform = data.get("platform", "")
    private = data.get("private", False)
    description = data.get("description", "")
    raw_name = data.get("name", "").strip() or project.get("name", "").strip()
    name = re.sub(r"[^\w.-]+", "-", raw_name).strip("-.")
    if not name:
        return jsonify({"error": "Tên repository không hợp lệ"}), 400
    settings = storage_fn("load_settings")()

    if platform == "both":
        github_token = storage_fn("get_token")("github_token")
        gitea_token = storage_fn("get_token")("gitea_token")
        gitea_server = settings.get("gitea_server_url", "")
        errors = []
        github_url = None
        gitea_url = None

        if github_token:
            github_url = create_github_repo(github_token, name, description, private, auto_init=False)
            if not github_url:
                errors.append("GitHub thất bại")
        else:
            errors.append("Chưa có GitHub token")

        if gitea_token and gitea_server:
            gitea_url = create_gitea_repo(gitea_token, gitea_server, name, description, private, auto_init=False)
            if not gitea_url:
                errors.append("Gitea thất bại")
        else:
            errors.append("Chưa cấu hình Gitea")

        if not github_url and not gitea_url:
            return jsonify({"error": f"Không tạo được repo nào: {'; '.join(errors)}"}), 500

        if github_url and gitea_url:
            try:
                setup_multi_push(path, github_url, gitea_url)
            except Exception:
                pass
        elif github_url:
            git_set_or_add_remote(path, "origin", github_url)
        elif gitea_url:
            git_set_or_add_remote(path, "origin", gitea_url)

        projects = storage_fn("load_projects")()
        for p in projects:
            if p["id"] == project_id:
                if github_url:
                    p["github_remote"] = github_url
                if gitea_url:
                    p["gitea_remote"] = gitea_url
                break
        storage_fn("save_projects")(projects)

        msg = (
            "Đã tạo remote trên GitHub & Gitea"
            if github_url and gitea_url
            else f"Đã tạo remote trên {'GitHub' if github_url else 'Gitea'}"
        )
        return jsonify({"success": True, "message": msg, "github_url": github_url, "gitea_url": gitea_url})

    existing_remotes = git_remote_list(path)
    origin_remote = next((rm for rm in existing_remotes if rm["name"] == "origin"), None)

    if platform == "github":
        token = storage_fn("get_token")("github_token")
        if not token:
            return jsonify({"error": "Chưa cấu hình GitHub token. Hãy vào Cài đặt -> Dịch vụ & Token để lưu Token."}), 400
        clone_url = create_github_repo(token, name, description, private, auto_init=False)
        if not clone_url:
            return jsonify({"error": "Tạo GitHub repo thất bại. Hãy kiểm tra lại kết nối mạng hoặc quyền của Token."}), 500

        if origin_remote and (
            "gitea" in origin_remote["url"].lower()
            or "3002" in origin_remote["url"]
            or "nas152" in origin_remote["url"].lower()
            or "192.168." in origin_remote["url"]
        ):
            try:
                setup_multi_push(path, clone_url, origin_remote["url"])
            except Exception:
                git_set_or_add_remote(path, "github", clone_url)
        else:
            git_set_or_add_remote(path, "origin", clone_url)

    elif platform == "gitea":
        token = storage_fn("get_token")("gitea_token")
        server_url = settings.get("gitea_server_url", "")
        if not token or not server_url:
            return jsonify({"error": "Chưa cấu hình Gitea trong Cài đặt"}), 400
        clone_url = create_gitea_repo(token, server_url, name, description, private, auto_init=False)
        if not clone_url:
            return jsonify({"error": "Tạo Gitea repo thất bại. Hãy kiểm tra URL máy chủ hoặc Token."}), 500

        if origin_remote and "github" in origin_remote["url"].lower():
            try:
                setup_multi_push(path, origin_remote["url"], clone_url)
            except Exception:
                git_set_or_add_remote(path, "gitea", clone_url)
        else:
            git_set_or_add_remote(path, "origin", clone_url)
    else:
        return jsonify({"error": "Platform phải là 'github', 'gitea' hoặc 'both'"}), 400

    projects = storage_fn("load_projects")()
    for p in projects:
        if p["id"] == project_id:
            if platform == "github":
                p["github_remote"] = clone_url
                if origin_remote and (
                    "gitea" in origin_remote["url"].lower()
                    or "3002" in origin_remote["url"]
                    or "nas152" in origin_remote["url"].lower()
                    or "192.168." in origin_remote["url"]
                ):
                    p["gitea_remote"] = origin_remote["url"]
            elif platform == "gitea":
                p["gitea_remote"] = clone_url
                if origin_remote and "github" in origin_remote["url"].lower():
                    p["github_remote"] = origin_remote["url"]
            break
    storage_fn("save_projects")(projects)

    push_msg = ""
    if data.get("push_now", False):
        try:
            push_res = git_push(path)
            if not push_res.get("success"):
                push_err = (push_res.get("error") or push_res.get("stderr") or "").strip()
                if push_err:
                    push_msg = f" (Đẩy code gặp lỗi: {push_err})"
        except Exception as e_push:
            _app.log.warning(f"Push after create remote error: {e_push}")
            push_msg = f" (Không thể tự động đẩy: {e_push})"

    return jsonify({"success": True, "message": f"Đã kết nối repo trên {platform} thành công!{push_msg}", "clone_url": clone_url})


@projects_bp.route("/api/projects/<project_id>/reveal-file", methods=["POST"])
def api_reveal_file(project_id):
    """Mở file hoặc thư mục trong Explorer/Finder một cách an toàn trong phạm vi dự án."""
    import app as _app

    project = find_project(project_id)
    if not project:
        return jsonify({"error": "Dự án không tồn tại"}), 404
    data = request.get_json(force=True) or {}
    rel_path = (data.get("file") or "").strip()
    if not rel_path:
        return jsonify({"error": "Thiếu đường dẫn file"}), 400
    try:
        proj_root = Path(project["path"]).resolve()
        target = (proj_root / rel_path).resolve()
        target.relative_to(proj_root)
    except Exception:
        return jsonify({"error": "Đường dẫn không hợp lệ"}), 400
    if not target.exists():
        return jsonify({"error": f"Không tìm thấy: {target}"}), 404
    try:
        if sys.platform == "win32":
            _app.subprocess.Popen(["explorer", f"/select,{target}"])
        elif sys.platform == "darwin":
            _app.subprocess.Popen(["open", "-R", str(target)])
        else:
            _app.subprocess.Popen(["xdg-open", str(target.parent)])
        return jsonify({"success": True, "path": str(target)})
    except Exception as e:
        return jsonify({"error": str(e)}), 500
