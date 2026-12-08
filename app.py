"""Git Smart Manager — Flask application entry point and Blueprint registration."""

import logging
import subprocess
import webbrowser
from threading import Timer

from flask import Flask

from gsm.config import APP_NAME, APP_VERSION, DEFAULT_PORT, DATA_DIR
from gsm.storage import (
    get_token,
    load_projects,
    load_settings,
    save_projects,
    save_settings,
    set_token,
    update_project_ota,
    update_project_ota_config,
)
from gsm.git_utils import (
    git_push_all,
    git_remote_list,
    is_git_repo,
)
from gsm.api_utils import (
    create_gitea_release,
    create_github_release,
    list_github_repos,
    upload_gitea_asset,
    upload_github_asset,
)
from gsm.ota_utils import (
    find_release_assets,
    publish_two_repo_ota,
    publish_waze_ota,
    sync_version_to_nas,
)
from gsm.routes import register_blueprints
from gsm.routes.common import find_project as _find_project

__all__ = [
    "app",
    "log",
    "subprocess",
    "get_token",
    "load_projects",
    "load_settings",
    "save_projects",
    "save_settings",
    "set_token",
    "update_project_ota",
    "update_project_ota_config",
    "git_push_all",
    "git_remote_list",
    "is_git_repo",
    "create_gitea_release",
    "create_github_release",
    "list_github_repos",
    "upload_gitea_asset",
    "upload_github_asset",
    "find_release_assets",
    "publish_two_repo_ota",
    "publish_waze_ota",
    "sync_version_to_nas",
    "_find_project",
    "find_free_port",
    "open_browser",
    "main",
]

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
log = logging.getLogger("gsm")

app = Flask(__name__)
register_blueprints(app)


def find_free_port(start: int = DEFAULT_PORT, max_tries: int = 50) -> int:
    import socket

    for port in range(start, start + max_tries):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            if s.connect_ex(("127.0.0.1", port)) != 0:
                return port
    raise RuntimeError("No free port found")


def open_browser(port: int, delay: float = 1.0) -> None:
    def _open():
        webbrowser.open(f"http://127.0.0.1:{port}")

    Timer(delay, _open).start()


def main():
    port = find_free_port()
    log.info("=" * 50)
    log.info(f"  {APP_NAME} v{APP_VERSION}")
    log.info(f"  Data dir: {DATA_DIR}")
    log.info(f"  Server:   http://127.0.0.1:{port}")
    log.info("=" * 50)
    open_browser(port, delay=1.5)
    app.run(host="127.0.0.1", port=port, debug=False, use_reloader=False, threaded=True)


if __name__ == "__main__":
    main()
