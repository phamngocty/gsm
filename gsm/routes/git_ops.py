"""Git status, commits, staging, diff, archive, and author profile routes."""

import json
import os
import tempfile
from flask import Blueprint, Response, jsonify, request, send_file, stream_with_context

from gsm.git_utils import (
    get_recent_commits,
    get_status,
    git_archive_zip,
    git_branch_create,
    git_branch_delete,
    git_branch_list,
    git_branch_switch,
    git_commit,
    git_custom_command,
    git_diff,
    git_diff_parsed,
    git_fetch,
    git_get_author,
    git_get_suggested_authors,
    git_init,
    git_log_detailed,
    git_log_graph,
    git_merge,
    git_pull,
    git_push,
    git_push_all,
    git_push_tag,
    git_read_file,
    git_remote_add,
    git_remote_list,
    git_remote_remove,
    git_reset,
    git_resolve_conflict,
    git_set_author,
    git_stage_all,
    git_stage_all_progress,
    git_stage_file,
    git_stash_drop,
    git_stash_list,
    git_stash_pop,
    git_stash_push,
    git_tag_create,
    git_tag_delete,
    git_tag_list,
    git_tree,
    git_unlock,
    git_unstage_file,
    has_multi_push,
    is_git_repo,
    setup_multi_push,
)
from gsm.routes.common import find_project, git_result, require_project, storage_fn, update_status_cache
from gsm.storage import delete_saved_git_author, get_saved_git_authors, save_git_author_profile

git_ops_bp = Blueprint("git_ops", __name__)


@git_ops_bp.route("/api/projects/<project_id>/status", methods=["GET"])
def api_project_status(project_id):
    project = find_project(project_id)
    if not project:
        return jsonify({"error": "Không tìm thấy"}), 404
    path = project.get("path", "")
    if not path or not os.path.isdir(path):
        return jsonify({"error": "Thư mục không tồn tại"}), 404
    if not is_git_repo(path):
        return jsonify({"error": "Không phải git repo"}), 400
    status = get_status(path)
    update_status_cache(
        project_id,
        {
            "branch": status.get("branch", "—"),
            "has_changes": len(status.get("files", [])) > 0,
            "has_conflict": status.get("has_conflict", False),
        },
    )
    return jsonify(status)


@git_ops_bp.route("/api/projects/<project_id>/commits", methods=["GET"])
def api_project_commits(project_id):
    limit = request.args.get("limit", 10, type=int)
    project = find_project(project_id)
    if not project:
        return jsonify({"error": "Không tìm thấy"}), 404
    path = project.get("path", "")
    if not path or not os.path.isdir(path):
        return jsonify({"error": "Thư mục không tồn tại"}), 404
    return jsonify(get_recent_commits(path, limit=limit))


@git_ops_bp.route("/api/projects/<project_id>/git/<cmd>", methods=["POST"])
def api_git_command(project_id, cmd):
    import app as _app

    no_git_cmds = ["init"]
    project, err = require_project(project_id, require_git=cmd not in no_git_cmds)
    if err:
        return jsonify({"error": err}), 400
    path = project["path"]
    data = request.get_json(silent=True) or {}

    def _do_push():
        remote = data.get("remote", "origin")
        if remote == "origin":
            gh = project.get("github_remote", "")
            gt = project.get("gitea_remote", "")
            if not gh or not gt:
                for rm in git_remote_list(path):
                    u = rm.get("url", "")
                    if "github.com" in u and not gh:
                        gh = u
                    elif ("gitea" in u or ":3002" in u or "nas152" in u) and not gt:
                        gt = u
            if gh and gt and not has_multi_push(path):
                try:
                    setup_multi_push(path, gh, gt)
                except Exception as e_mp:
                    _app.log.warning(f"Auto setup_multi_push error in push: {e_mp}")
        return git_result(git_push(path, remote, data.get("branch", ""), data.get("force", False)))

    cmd_map = {
        "stage_file": lambda: git_result(git_stage_file(path, data.get("file", ""))),
        "unstage_file": lambda: git_result(git_unstage_file(path, data.get("file", ""))),
        "stage_all": lambda: git_result(git_stage_all(path)),
        "commit": lambda: git_result(
            git_commit(path, data.get("message", ""), allow_mass_delete=bool(data.get("allow_mass_delete", False)))
        ),
        "push": _do_push,
        "push_all": lambda: git_result(git_push_all(path, data.get("force", False))),
        "pull": lambda: git_result(git_pull(path, data.get("remote", "origin"), data.get("branch", ""))),
        "fetch": lambda: git_result(git_fetch(path, data.get("remote", ""))),
        "unlock": lambda: git_result(git_unlock(path)),
        "branch_list": lambda: jsonify(git_branch_list(path)),
        "branch_create": lambda: git_result(git_branch_create(path, data.get("name", ""), data.get("from", ""))),
        "branch_delete": lambda: git_result(git_branch_delete(path, data.get("name", ""))),
        "branch_switch": lambda: git_result(git_branch_switch(path, data.get("name", ""))),
        "merge": lambda: git_result(git_merge(path, data.get("branch", ""))),
        "stash_push": lambda: git_result(git_stash_push(path, data.get("message", ""))),
        "stash_pop": lambda: git_result(git_stash_pop(path)),
        "stash_list": lambda: jsonify(git_stash_list(path)),
        "stash_drop": lambda: git_result(git_stash_drop(path, data.get("ref", "stash@{0}"))),
        "log": lambda: jsonify(git_log_detailed(path, data.get("limit", 50), data.get("branch", ""))),
        "graph": lambda: jsonify(git_log_graph(path, data.get("limit", 50), data.get("all", True))),
        "diff": lambda: jsonify({"content": git_diff(path, data.get("file", ""), data.get("staged", False))}),
        "diff_detail": lambda: jsonify(
            git_diff_parsed(path, data.get("file", ""), data.get("staged", False), data.get("commit", ""))
        ),
        "resolve_conflict": lambda: git_result(git_resolve_conflict(path, data.get("file", ""), data.get("choice", "ours"))),
        "remote_list": lambda: jsonify(git_remote_list(path)),
        "remote_add": lambda: git_result(git_remote_add(path, data.get("name", ""), data.get("url", ""))),
        "remote_remove": lambda: git_result(git_remote_remove(path, data.get("name", ""))),
        "reset": lambda: git_result(git_reset(path, data.get("mode", "mixed"), data.get("target", "HEAD"))),
        "tag_list": lambda: jsonify(git_tag_list(path)),
        "tag_create": lambda: git_result(git_tag_create(path, data.get("name", ""), data.get("message", ""))),
        "tag_delete": lambda: git_result(git_tag_delete(path, data.get("name", ""))),
        "push_tag": lambda: git_result(git_push_tag(path, data.get("tag", ""), data.get("remote", "origin"))),
        "init": lambda: git_result(git_init(path)),
        "tree": lambda: jsonify(git_tree(path, data.get("branch", ""))),
        "read_file": lambda: jsonify({"content": git_read_file(path, data.get("file", ""), data.get("branch", ""))}),
        "custom": lambda: git_result(git_custom_command(path, data.get("command", ""))),
    }
    fn = cmd_map.get(cmd)
    if not fn:
        return jsonify({"error": f"Unknown git command: {cmd}"}), 400
    try:
        return fn()
    except Exception as e:
        return jsonify({"error": str(e), "success": False}), 500


@git_ops_bp.route("/api/projects/<project_id>/stage-all-stream", methods=["POST"])
def api_stage_all_stream(project_id):
    project, err = require_project(project_id, require_git=True)
    if err:
        return jsonify({"error": err, "success": False}), 400
    path = project["path"]

    def generate():
        for event in git_stage_all_progress(path):
            yield json.dumps(event) + "\n"

    return Response(stream_with_context(generate()), mimetype="application/x-ndjson")


@git_ops_bp.route("/api/projects/<project_id>/diff-detail", methods=["GET", "POST"])
def api_project_diff_detail(project_id):
    project, err = require_project(project_id, require_git=True)
    if err:
        return jsonify({"error": err}), 400
    data = request.get_json(silent=True) or {}
    file_path = request.args.get("file") or data.get("file", "")
    commit = request.args.get("commit") or data.get("commit", "")
    staged = request.args.get("staged", "false").lower() == "true" or data.get("staged", False)
    return jsonify(git_diff_parsed(project["path"], file_path=file_path, staged=staged, commit_hash=commit))


@git_ops_bp.route("/api/projects/<project_id>/archive-zip", methods=["GET"])
@git_ops_bp.route("/api/git/archive-zip", methods=["GET"])
def api_archive_zip(project_id=None):
    pid = project_id or request.args.get("id") or request.args.get("project_id")
    if not pid:
        return jsonify({"error": "Thiếu project_id"}), 400
    project, err = require_project(pid, require_git=True)
    if err:
        return jsonify({"error": err}), 400
    ref = request.args.get("ref", "HEAD").strip() or "HEAD"
    tmp_file = tempfile.NamedTemporaryFile(suffix=".zip", delete=False)
    tmp_path = tmp_file.name
    tmp_file.close()

    res = git_archive_zip(project["path"], ref, tmp_path)
    if not res.get("success"):
        if os.path.exists(tmp_path):
            os.remove(tmp_path)
        return jsonify({"error": res.get("error", "Lỗi tạo file zip")}), 500

    safe_name = "".join(c if c.isalnum() or c in "-_" else "_" for c in project.get("name", "project"))
    safe_ref = "".join(c if c.isalnum() or c in "-_." else "_" for c in ref)
    download_filename = f"{safe_name}-{safe_ref}.zip"
    return send_file(tmp_path, as_attachment=True, download_name=download_filename, mimetype="application/zip")


@git_ops_bp.route("/api/git/author", methods=["GET"])
def api_get_git_author():
    project_path = request.args.get("project_path", "").strip()
    author = git_get_author(project_path)
    saved = get_saved_git_authors()

    projects = storage_fn("load_projects")()
    paths = [p.get("path") for p in projects if p.get("path")]
    suggestions = git_get_suggested_authors(paths)

    return jsonify({
        "author": author,
        "saved_authors": saved,
        "suggestions": suggestions,
    })


@git_ops_bp.route("/api/git/author", methods=["POST"])
def api_set_git_author():
    data = request.get_json(force=True) or {}
    name = data.get("name", "").strip()
    email = data.get("email", "").strip()
    scope = data.get("scope", "global").strip()
    project_path = data.get("project_path", "").strip()
    save_profile = data.get("save_profile", True)

    if not name or not email:
        return jsonify({"error": "Tên và email không được để trống"}), 400

    res = git_set_author(name, email, scope=scope, project_path=project_path)
    if not res.get("success"):
        return jsonify({"error": res.get("error", "Lỗi cấu hình Git")}), 400

    if save_profile:
        save_git_author_profile(name, email)

    return jsonify({
        "success": True,
        "message": f"Đã cập nhật tác giả Git ({'Toàn hệ thống' if scope == 'global' else 'Dự án'})",
        "author": git_get_author(project_path),
        "saved_authors": get_saved_git_authors(),
    })


@git_ops_bp.route("/api/git/saved-authors", methods=["POST", "DELETE"])
def api_manage_saved_authors():
    data = request.get_json(force=True) or {}
    if request.method == "POST":
        name = data.get("name", "").strip()
        email = data.get("email", "").strip()
        if not name or not email:
            return jsonify({"error": "Tên và email không được để trống"}), 400
        saved = save_git_author_profile(name, email)
        return jsonify({"success": True, "saved_authors": saved})
    email = data.get("email", "").strip()
    if not email:
        return jsonify({"error": "Thiếu email để xoá"}), 400
    saved = delete_saved_git_author(email)
    return jsonify({"success": True, "saved_authors": saved})
