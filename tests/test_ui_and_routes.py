import unittest
from pathlib import Path
from unittest.mock import patch
import requests


class TestArchitectureAndBlueprints(unittest.TestCase):
    def test_blueprints_registered(self):
        """AC-BE-01: app.py registers the 5 modular Blueprints."""
        import app as gsm_app

        expected = {"projects", "git_ops", "ota", "settings", "dialogs"}
        self.assertTrue(
            expected.issubset(set(gsm_app.app.blueprints.keys())),
            f"Missing blueprints: {expected - set(gsm_app.app.blueprints.keys())}",
        )


class TestOfflineAndTimeoutHandling(unittest.TestCase):
    @patch("requests.get")
    @patch("gsm.storage.get_token", return_value="ghp_test_token")
    def test_github_repos_offline_returns_structured_response(self, _mock_tok, mock_get):
        """AC-NET-01: /api/github/repos handles network timeout gracefully with offline=True."""
        import app as gsm_app

        mock_get.side_effect = requests.exceptions.Timeout("Connection timed out")
        client = gsm_app.app.test_client()
        resp = client.get("/api/github/repos")
        self.assertIn(resp.status_code, (200, 503))
        data = resp.get_json()
        self.assertIsInstance(data, dict)
        self.assertTrue(data.get("offline"))
        self.assertFalse(data.get("success", True))

    @patch("requests.get")
    @patch("gsm.storage.load_settings", return_value={"gitea_server_url": "http://192.168.1.114:3002", "gitea_username": "ty"})
    @patch("gsm.storage.get_token", return_value="gitea_tok")
    def test_gitea_repos_offline_returns_structured_response(self, _mock_tok, _mock_set, mock_get):
        """AC-NET-01: /api/gitea/repos handles connection error gracefully with offline=True."""
        import app as gsm_app

        mock_get.side_effect = requests.exceptions.ConnectionError("Host unreachable")
        client = gsm_app.app.test_client()
        resp = client.get("/api/gitea/repos")
        self.assertIn(resp.status_code, (200, 503))
        data = resp.get_json()
        self.assertIsInstance(data, dict)
        self.assertTrue(data.get("offline"))
        self.assertFalse(data.get("success", True))


class TestZeroBuildUIContracts(unittest.TestCase):
    def test_index_and_static_assets_served(self):
        """AC-UI-01: Zero-build static CSS and ES Module JS assets all serve HTTP 200."""
        import app as gsm_app

        client = gsm_app.app.test_client()
        resp = client.get("/")
        self.assertEqual(resp.status_code, 200)
        html = resp.get_data(as_text=True)
        self.assertIn('type="module"', html)

        assets = [
            "/static/css/tokens.css",
            "/static/css/layout.css",
            "/static/css/components.css",
            "/static/css/style.css",
            "/static/js/icons.js",
            "/static/js/api.js",
            "/static/js/state.js",
            "/static/js/command_palette.js",
            "/static/js/diff_viewer.js",
            "/static/js/app.js",
        ]
        for url in assets:
            r = client.get(url)
            self.assertEqual(r.status_code, 200, f"Asset failed to serve: {url}")

    def test_ui_features_in_rendered_html(self):
        """AC-UI-02/04/05: Theme toggle, Command Palette, and Unified/Split diff controls exist in HTML."""
        import app as gsm_app

        client = gsm_app.app.test_client()
        html = client.get("/").get_data(as_text=True)
        self.assertIn("toggleTheme", html)
        self.assertIn("commandPalette", html)
        self.assertIn("diffViewMode", html)

    def test_diff_viewer_large_file_guard_present(self):
        """AC-UI-05: diff_viewer.js enforces >2000-line / binary guard."""
        js_path = Path(__file__).resolve().parent.parent / "static" / "js" / "diff_viewer.js"
        self.assertTrue(js_path.exists(), "diff_viewer.js missing")
        src = js_path.read_text(encoding="utf-8")
        self.assertIn("2000", src)
        self.assertIn("forceRenderLargeDiff", src)

    def test_icons_module_exports_svg_registry(self):
        """AC-UI-03: icons.js exports offline SVG icon registry and helper."""
        icons_path = Path(__file__).resolve().parent.parent / "static" / "js" / "icons.js"
        self.assertTrue(icons_path.exists(), "icons.js missing")
        src = icons_path.read_text(encoding="utf-8")
        self.assertIn("export const ICONS", src)
        self.assertIn("export function iconSvg", src)
        self.assertIn("<svg", src)


if __name__ == "__main__":
    unittest.main()
