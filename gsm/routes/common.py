"""Shared helpers, status cache, and test-compatible symbol resolution for Blueprints."""

import os
import time
import uuid
from datetime import datetime
from threading import Lock
from typing import Optional

from flask import jsonify

from gsm import storage as _storage_mod
from gsm.git_utils import is_git_repo, get_status_summary

_STATUS_CACHE: dict[str, tuple[float, dict]] = {}
_STATUS_CACHE_LOCK = Lock()
_STATUS_CACHE_TTL = 10.0

# Capture original function identities before any @patch("app.*") is applied.
_ORIG_STORAGE_FNS = {
    "load_projects": _storage_mod.load_projects,
    "save_projects": _storage_mod.save_projects,
    "load_settings": _storage_mod.load_settings,
    "save_settings": _storage_mod.save_settings,
    "get_token": _storage_mod.get_token,
    "set_token": _storage_mod.set_token,
    "update_project_ota": _storage_mod.update_project_ota,
    "update_project_ota_config": _storage_mod.update_project_ota_config,
}


def storage_fn(name: str):
    """Resolve storage function, honoring both @patch('app.<name>') and @patch('gsm.storage.<name>')."""
    import app as _app

    app_fn = getattr(_app, name, None)
    orig_fn = _ORIG_STORAGE_FNS.get(name)
    if app_fn is not None and orig_fn is not None and app_fn is not orig_fn:
        return app_fn
    return getattr(_storage_mod, name)


def new_id() -> str:
    return uuid.uuid4().hex[:12]


def now_iso() -> str:
    return datetime.now().isoformat(timespec="seconds")


def find_project(project_id: str) -> Optional[dict]:
    import app as _app

    app_find = getattr(_app, "_find_project", None)
    if app_find is not None and app_find is not find_project:
        return app_find(project_id)
    projects = storage_fn("load_projects")()
    for p in projects:
        if p["id"] == project_id:
            return p
    return None


def require_project(project_id: str, require_git: bool = True):
    import app as _app

    project = find_project(project_id)
    if not project:
        return None, "Không tìm thấy"
    path = project.get("path", "")
    if not path or not os.path.isdir(path):
        return None, "Thư mục không tồn tại"
    if require_git and not _app.is_git_repo(path):
        return None, "Không phải git repository"
    return project, None


def git_result(result: dict):
    if result.get("success"):
        return jsonify(result), 200
    if "error" not in result:
        result["error"] = (result.get("stderr") or result.get("stdout") or "").strip() or "Git command failed"
    return jsonify(result), 400


def update_status_cache(project_id: str, summary: dict) -> None:
    with _STATUS_CACHE_LOCK:
        _STATUS_CACHE[project_id] = (time.time(), summary)


def cached_status(project: dict) -> dict:
    pid = project.get("id", "")
    path = project.get("path", "")
    now = time.time()
    if pid:
        with _STATUS_CACHE_LOCK:
            cached = _STATUS_CACHE.get(pid)
            if cached and (now - cached[0]) < _STATUS_CACHE_TTL:
                return cached[1]
    if not path or not is_git_repo(path):
        summary = {"branch": "—", "has_changes": False, "has_conflict": False}
    else:
        summary = get_status_summary(path, timeout=2.0)
    update_status_cache(pid, summary)
    return summary
