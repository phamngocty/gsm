"""OTA detection, release, Dual-Repo OTA, Waze OTA, and template routes."""

import json
import os
import subprocess
import sys

from flask import Blueprint, jsonify, request

from gsm.git_utils import (
    git_commit,
    git_push,
    git_push_tag,
    git_remote_list,
    git_stage_all,
    git_stage_file,
    git_tag_create,
    is_git_repo,
)
from gsm.routes.common import find_project, storage_fn

ota_bp = Blueprint("ota", __name__)


@ota_bp.route("/api/projects/<project_id>/toggle-ota", methods=["POST"])
def api_project_toggle_ota(project_id):
    data = request.get_json(silent=True) or {}
    enable = data.get("enable_ota")
    if enable is None:
        p = find_project(project_id)
        if not p: return jsonify({"error": "Không tìm thấy"}), 404
        enable = not p.get("enable_ota", False)
    ok = storage_fn("update_project_ota")(project_id, enable)
    if not ok:
        return jsonify({"error": "Không tìm thấy"}), 404
    return jsonify({"success": True, "enable_ota": enable})


@ota_bp.route("/api/projects/<project_id>/ota-config", methods=["GET", "POST"])
def api_project_ota_config(project_id):
    """Lấy hoặc lưu cấu hình file phát hành OTA tùy ý (HTML, tài liệu, file bổ sung)."""
    project = find_project(project_id)
    if not project:
        return jsonify({"error": "Không tìm thấy dự án"}), 404

    if request.method == "POST":
        data = request.get_json(silent=True) or {}
        ok = storage_fn("update_project_ota_config")(project_id, data)
        if not ok:
            return jsonify({"error": "Lưu cấu hình thất bại"}), 500
        return jsonify({"success": True, "message": "Đã lưu cấu hình file OTA thành công!"})

    return jsonify({
        "ota_extra_files": project.get("ota_extra_files", []),
        "ota_apk_path": project.get("ota_apk_path", ""),
        "ota_bin_path": project.get("ota_bin_path", ""),
        "ota_oled_bin_path": project.get("ota_oled_bin_path", ""),
        "ota_public_repo_url": project.get("ota_public_repo_url", ""),
    })


@ota_bp.route("/api/projects/<project_id>/init-ota-template", methods=["POST"])
def api_project_init_ota_template(project_id):
    project = find_project(project_id)
    if not project: return jsonify({"error": "Không tìm thấy dự án"}), 404
    path = project.get("path", "")
    if not path or not os.path.isdir(path): return jsonify({"error": "Thư mục dự án không tồn tại"}), 400

    created = []
    version_file = os.path.join(path, "version.json")
    if not os.path.exists(version_file):
        sample_version = {
            "app": {
                "versionCode": 1,
                "versionName": "1.0.0",
                "apkUrl": "https://raw.githubusercontent.com/<user>/<repo>/releases/download/v1.0.0/app-release.apk",
                "changelog": "Khởi tạo phiên bản đầu tiên"
            },
            "firmware": {
                "versionCode": 1,
                "versionName": "1.0.0",
                "binUrl": "https://raw.githubusercontent.com/<user>/<repo>/releases/download/v1.0.0/firmware.bin",
                "oledBinUrl": "",
                "changelog": "Khởi tạo firmware ban đầu"
            }
        }
        with open(version_file, "w", encoding="utf-8") as f:
            json.dump(sample_version, f, indent=2, ensure_ascii=False)
        created.append("version.json")

    guide_file = os.path.join(path, "OTA_GUIDE.md")
    if not os.path.exists(guide_file):
        guide_content = """# 🚀 Hướng Dẫn Tích Hợp Cập Nhật OTA (Firmware & Android App)

Tài liệu này hướng dẫn cách kết nối và tạo hệ thống tự động cập nhật Firmware OTA (ESP32) và Android App từ xa thông qua GitHub/Gitea Release.

---

## 1. Cơ Chế Hoạt Động (Architecture)
1. **Lưu trữ Metadata (`version.json`)**: File `version.json` đặt tại root của repository hoặc trên hosting (GitHub Raw, Gitea Raw, NAS).
2. **Kiểm tra phiên bản**:
   - Thiết bị (ESP32) hoặc App (Android) định kỳ hoặc khi khởi động sẽ tải file `version.json`.
   - So sánh `versionCode` trên server với `versionCode` hiện tại trong thiết bị.
3. **Thực thi cập nhật**:
   - Nếu `server.versionCode > local.versionCode`: Thiết bị tải file `.bin` (firmware) hoặc `.apk` (app) về và nạp vào bộ nhớ.

---

## 2. Cấu Trúc File `version.json` Mẫu
```json
{
  "app": {
    "versionCode": 1,
    "versionName": "1.0.0",
    "apkUrl": "https://<domain>/releases/download/v1.0.0/app-release.apk",
    "changelog": "Khởi tạo phiên bản đầu tiên"
  },
  "firmware": {
    "versionCode": 1,
    "versionName": "1.0.0",
    "binUrl": "https://<domain>/releases/download/v1.0.0/firmware.bin",
    "changelog": "Khởi tạo firmware"
  }
}
```

---

## 3. Mã Nguồn Mẫu Cho ESP32 (Arduino / PlatformIO - WiFi HTTP OTA)

Thêm các thư viện cần thiết vào `platformio.ini`:
```ini
lib_deps =
    bblanchon/ArduinoJson @ ^6.21.3
```

Trong file C++ (`main.cpp`):
```cpp
#include <WiFi.h>
#include <HTTPClient.h>
#include <HTTPUpdate.h>
#include <ArduinoJson.h>

const int CURRENT_FW_VERSION = 1;
const char* VERSION_CHECK_URL = "https://raw.githubusercontent.com/<user>/<repo>/main/version.json";

void checkAndPerformOTA() {
    if (WiFi.status() != WL_CONNECTED) return;

    HTTPClient http;
    http.begin(VERSION_CHECK_URL);
    int httpCode = http.GET();

    if (httpCode == HTTP_CODE_OK) {
        String payload = http.getString();
        DynamicJsonDocument doc(1024);
        deserializeJson(doc, payload);

        int remoteVer = doc["firmware"]["versionCode"];
        const char* binUrl = doc["firmware"]["binUrl"];

        if (remoteVer > CURRENT_FW_VERSION && binUrl != nullptr && strlen(binUrl) > 0) {
            Serial.printf("Phat hien ban moi: v%d -> v%d. Tien hanh nap OTA...\\n", CURRENT_FW_VERSION, remoteVer);
            WiFiClient client;
            httpUpdate.setLedPin(2, LOW); // Đèn báo nạp
            t_httpUpdate_return ret = httpUpdate.update(client, binUrl);

            switch (ret) {
                case HTTP_UPDATE_FAILED:
                    Serial.printf("Loi OTA: (%d): %s\\n", httpUpdate.getLastError(), httpUpdate.getLastErrorString().c_str());
                    break;
                case HTTP_UPDATE_NO_UPDATES:
                    Serial.println("Khong co ban cap nhat moi.");
                    break;
                case HTTP_UPDATE_OK:
                    Serial.println("Cap nhat thanh cong! Dang khoi dong lai...");
                    break;
            }
        }
    }
    http.end();
}
```

---

## 4. Mã Nguồn Mẫu Cho Android (Kotlin)
Đọc `version.json`, so sánh `BuildConfig.VERSION_CODE`, và mở intent cài đặt APK qua `FileProvider`:
```kotlin
fun checkAppUpdate(context: Context, versionUrl: String) {
    CoroutineScope(Dispatchers.IO).launch {
        try {
            val jsonStr = URL(versionUrl).readText()
            val jsonObj = JSONObject(jsonStr)
            val appObj = jsonObj.getJSONObject("app")
            val remoteVerCode = appObj.getInt("versionCode")
            val apkUrl = appObj.getString("apkUrl")
            val changelog = appObj.optString("changelog")

            val currentVerCode = context.packageManager.getPackageInfo(context.packageName, 0).versionCode
            if (remoteVerCode > currentVerCode) {
                withContext(Dispatchers.Main) {
                    // Hiển thị thông báo & tải APK về cài đặt
                }
            }
        } catch (e: Exception) {
            e.printStackTrace()
        }
    }
}
```
"""
        with open(guide_file, "w", encoding="utf-8") as f:
            f.write(guide_content)
        created.append("OTA_GUIDE.md")

    return jsonify({
        "success": True,
        "created": created,
        "message": f"Đã khởi tạo thành công: {', '.join(created)}" if created else "Các file version.json và OTA_GUIDE.md đã tồn tại sẵn trong dự án."
    })



@ota_bp.route("/api/projects/<project_id>/gitea-release", methods=["POST"])
def api_create_gitea_release(project_id):
    import app as _app
    from urllib.parse import urlparse
    project = find_project(project_id)
    if not project: return jsonify({"error": "Không tìm thấy"}), 404
    gitea_url = project.get("gitea_remote", "")
    if not gitea_url: return jsonify({"error": "Chưa có remote Gitea"}), 400

    settings = storage_fn("load_settings")()
    token = storage_fn("get_token")("gitea_token") or ""
    server_url = settings.get("gitea_server_url", "").rstrip("/")
    if not token or not server_url: return jsonify({"error": "Chưa cấu hình Gitea token"}), 400

    # Parse owner/repo from remote URL
    # e.g. http://192.168.1.114:3002/nas152/gsm.git → owner=nas152, repo=gsm
    parsed = urlparse(gitea_url)
    parts = parsed.path.strip("/").rstrip(".git").split("/")
    if len(parts) < 2: return jsonify({"error": "URL remote không hợp lệ"}), 400
    owner, repo = parts[-2], parts[-1]

    data = request.get_json(force=True) or {}
    tag_name = data.get("tag_name", "")
    name = data.get("name", tag_name)
    body = data.get("body", "")
    if not tag_name: return jsonify({"error": "Thiếu tên tag"}), 400

    result = _app.create_gitea_release(token, server_url, owner, repo, tag_name, name, body)
    if result:
        return jsonify({"success": True, "release": result, "html_url": result.get("html_url", "")})
    return jsonify({"error": "Tạo release trên Gitea thất bại"}), 400


@ota_bp.route("/api/projects/<project_id>/github-release", methods=["POST"])
def api_create_github_release(project_id):
    import app as _app
    from urllib.parse import urlparse
    project = find_project(project_id)
    if not project: return jsonify({"error": "Không tìm thấy"}), 404
    github_url = project.get("github_remote", "")
    if not github_url: return jsonify({"error": "Chưa có remote GitHub"}), 400

    token = storage_fn("get_token")("github_token") or ""
    if not token: return jsonify({"error": "Chưa cấu hình GitHub token"}), 400

    parsed = urlparse(github_url)
    parts = parsed.path.strip("/").rstrip(".git").split("/")
    if len(parts) < 2: return jsonify({"error": "URL remote không hợp lệ"}), 400
    owner, repo = parts[-2], parts[-1]

    data = request.get_json(force=True) or {}
    tag_name = data.get("tag_name", "")
    name = data.get("name", tag_name)
    body = data.get("body", "")
    if not tag_name: return jsonify({"error": "Thiếu tên tag"}), 400

    result = _app.create_github_release(token, owner, repo, tag_name, name, body)
    if result:
        return jsonify({"success": True, "release": result, "html_url": result.get("html_url", "")})
    return jsonify({"error": "Tạo release trên GitHub thất bại"}), 400



@ota_bp.route("/api/projects/<project_id>/ota-detect", methods=["GET"])
def api_ota_detect(project_id):
    import app as _app
    """Tự động quét thư mục dự án để tìm APK, BIN và thông tin version.json."""
    projects = storage_fn("load_projects")()
    project = next((p for p in projects if p["id"] == project_id), None)
    if not project:
        return jsonify({"error": "Dự án không tồn tại"}), 404

    local_path = project.get("path", "")
    data = _app.find_release_assets(local_path)

    # Khôi phục các cấu hình và danh sách file tùy ý đã lưu của người dùng
    data["saved_extra_files"] = project.get("ota_extra_files", [])
    data["saved_apk_path"] = project.get("ota_apk_path", "")
    data["saved_bin_path"] = project.get("ota_bin_path", "")
    data["saved_oled_bin_path"] = project.get("ota_oled_bin_path", "")
    data["saved_public_repo_url"] = project.get("ota_public_repo_url", "")
    return jsonify(data)


@ota_bp.route("/api/projects/<project_id>/waze-ota-release", methods=["POST"])
def api_create_waze_ota_release(project_id):
    import app as _app
    """Build (tùy chọn) và phát hành TYMAP Waze OTA lên GitHub Releases."""
    projects = storage_fn("load_projects")()
    project = next((p for p in projects if p["id"] == project_id), None)
    if not project:
        return jsonify({"error": "Dự án không tồn tại"}), 404

    data = request.get_json(force=True) or {}
    local_path = project.get("path", "")
    public_repo_url = (data.get("ota_public_repo_url") or data.get("public_repo_url") or project.get("ota_public_repo_url") or "https://github.com/phamngocty/tymapwebside.git").strip()
    build_waze = bool(data.get("build_waze", True))
    changelog = (data.get("changelog") or "").strip()

    try:
        res = _app.publish_waze_ota(
            project_path=local_path,
            public_repo_url=public_repo_url,
            build_waze=build_waze,
            changelog=changelog,
        )
        return jsonify(res)
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 400


@ota_bp.route("/api/projects/<project_id>/ota-release", methods=["POST"])
@ota_bp.route("/api/projects/<project_id>/release-ota", methods=["POST"])
def api_create_ota_release(project_id):
    import app as _app
    """Release OTA assets (APK & BIN) and update version.json to Gitea/GitHub."""
    projects = storage_fn("load_projects")()
    project = next((p for p in projects if p["id"] == project_id), None)
    if not project:
        return jsonify({"error": "Dự án không tồn tại"}), 404

    data = request.get_json(force=True) or {}
    tag_name = data.get("tag_name", "").strip()
    release_name = data.get("release_name", tag_name).strip()
    changelog = data.get("changelog", "").strip()
    apk_path = data.get("apk_path", "").strip()
    bin_path = data.get("bin_path", "").strip()
    oled_bin_path = data.get("oled_bin_path", "").strip()
    extra_files = data.get("extra_files", []) or []
    app_ver_code = data.get("app_version_code", 1)
    fw_ver_code = data.get("fw_version_code", 1)
    sync_nas = data.get("sync_nas", True)
    build_apk = data.get("build_apk", True)
    public_repo_url = (data.get("ota_public_repo_url") or data.get("public_repo_url") or project.get("ota_public_repo_url", "")).strip()

    if not tag_name:
        return jsonify({"error": "Thiếu Tag Name (ví dụ: v1.0.1)"}), 400

    # Tự động lưu vĩnh viễn cấu hình file phát hành và danh sách file tùy ý vào dự án
    storage_fn("update_project_ota_config")(project_id, {
        "ota_extra_files": extra_files,
        "ota_apk_path": apk_path,
        "ota_bin_path": bin_path,
        "ota_oled_bin_path": oled_bin_path,
        "ota_public_repo_url": public_repo_url,
    })

    logs = []
    local_path = project.get("path", "")
    
    # 1. Stage ALL changes, write version.json, commit ALL files & create tag (Repo 1 - Private)
    if local_path and is_git_repo(local_path):
        try:
            # Stage ALL modified/untracked files in repo
            git_stage_all(local_path)
            
            # Write version.json locally
            version_data = {
                "app": {
                    "versionCode": int(app_ver_code),
                    "versionName": tag_name.lstrip("v"),
                    "apkUrl": "",
                    "changelog": changelog
                },
                "firmware": {
                    "versionCode": int(fw_ver_code),
                    "versionName": tag_name.lstrip("v"),
                    "binUrl": "",
                    "oledBinUrl": "",
                    "changelog": changelog
                },
                "firmware_oled": {
                    "versionCode": int(fw_ver_code),
                    "versionName": tag_name.lstrip("v"),
                    "binUrl": "",
                    "changelog": changelog
                }
            }
            v_path = os.path.join(local_path, "version.json")
            with open(v_path, "w", encoding="utf-8") as f:
                json.dump(version_data, f, ensure_ascii=False, indent=2)
            
            # Đồng bộ trực tiếp vào app/build.gradle.kts nếu có
            tymap_path = os.path.join(local_path, "TYMAP")
            gradle_file = os.path.join(tymap_path, "app", "build.gradle.kts")
            if os.path.exists(gradle_file):
                try:
                    import re
                    with open(gradle_file, "r", encoding="utf-8") as gf:
                        g_content = gf.read()
                    g_content = re.sub(r'versionCode\s*=\s*\d+', f'versionCode = {int(app_ver_code)}', g_content)
                    g_content = re.sub(r'versionName\s*=\s*"[^"]+"', f'versionName = "{tag_name.lstrip("v")}"', g_content)
                    with open(gradle_file, "w", encoding="utf-8") as gf:
                        gf.write(g_content)
                    logs.append(f"📝 Đã đồng bộ build.gradle.kts: versionCode = {app_ver_code}, versionName = \"{tag_name.lstrip('v')}\"")
                except Exception as e_gradle:
                    logs.append(f"⚠️ Không thể cập nhật build.gradle.kts: {e_gradle}")

            # Tự động Build lại APK Android mang chính xác mã phiên bản mới (nếu bật tùy chọn)
            if build_apk and os.path.exists(tymap_path):
                logs.append(f"🔨 Đang tự động biên dịch Android APK cho phiên bản {tag_name}...")
                gradle_cmd = "gradlew.bat assembleDebug" if sys.platform == "win32" else "./gradlew assembleDebug"
                try:
                    res_gradle = subprocess.run(gradle_cmd, shell=True, cwd=tymap_path, capture_output=True, text=True, timeout=600)
                    if res_gradle.returncode == 0:
                        logs.append(f"✅ Đã build APK thành công với mã phiên bản {app_ver_code} ({tag_name})")
                        # Tự động phát hiện file APK mới tạo nếu apk_path chưa có hoặc chưa tồn tại
                        detected = _app.find_release_assets(local_path)
                        if detected.get("apk_path") and os.path.exists(detected["apk_path"]):
                            apk_path = detected["apk_path"]
                            logs.append(f"📦 Đã nhận diện APK mới tại: {apk_path}")
                    else:
                        logs.append(f"⚠️ Cảnh báo biên dịch APK: {res_gradle.stderr[:200] if res_gradle.stderr else res_gradle.stdout[:200]}")
                except Exception as e_build:
                    logs.append(f"⚠️ Không thể chạy build APK: {e_build}")

            git_stage_file(local_path, "version.json")
            git_stage_all(local_path)
            
            try:
                git_commit(local_path, f"release({tag_name}): full update release including version.json")
                logs.append(f"💾 Đã commit toàn bộ file dự án Repo 1 cho phiên bản {tag_name}")
            except Exception:
                pass # If nothing to commit

            try:
                git_tag_create(local_path, tag_name, f"Release {tag_name}")
                logs.append(f"✅ Đã tạo Git Tag cục bộ Repo 1: {tag_name}")
            except Exception:
                pass
                
            git_push(local_path)
            git_push_tag(local_path, tag_name)
            logs.append(f"🚀 Đã push TOÀN BỘ file & Tag {tag_name} lên các Remote Git (Repo 1)")
        except Exception as e:
            logs.append(f"⚠️ Cảnh báo Git commit/push: {str(e)}")

    settings = storage_fn("load_settings")()
    github_token = storage_fn("get_token")("github_token") or settings.get("github_token", "")

    # 2. XỬ LÝ THEO KIẾN TRÚC 2 REPOSITORY (Nếu người dùng cung cấp URL Repo 2 OTA Public)
    if public_repo_url:
        try:
            two_repo_res = _app.publish_two_repo_ota(
                project_path=local_path,
                public_repo_url=public_repo_url,
                tag_name=tag_name,
                app_ver_code=int(app_ver_code),
                fw_ver_code=int(fw_ver_code),
                changelog=changelog,
                apk_path=apk_path,
                bin_path=bin_path,
                oled_bin_path=oled_bin_path,
                extra_files=extra_files,
                github_token=github_token,
            )
            logs.extend(two_repo_res.get("logs", []))

            # Sync sang NAS nếu bật
            if sync_nas:
                try:
                    nas_ip = settings.get("nas_ip", "192.168.1.114")
                    nas_user = settings.get("nas_user", "nas152")
                    nas_pass = storage_fn("get_token")("nas_password") or settings.get("nas_password", "271000")
                    version_payload = {
                        "app": {
                            "versionCode": int(app_ver_code),
                            "versionName": tag_name.lstrip("v"),
                            "apkUrl": two_repo_res.get("apk_url", ""),
                            "apkName": os.path.basename(apk_path) if apk_path else "",
                            "changelog": changelog,
                        },
                        "firmware": {
                            "versionCode": int(fw_ver_code),
                            "versionName": tag_name.lstrip("v"),
                            "binUrl": two_repo_res.get("bin_url", ""),
                            "binName": os.path.basename(bin_path) if bin_path else "firmware.bin",
                            "secondaryBinUrl": two_repo_res.get("oled_bin_url", ""),
                            "oledBinUrl": two_repo_res.get("oled_bin_url", ""),
                            "changelog": changelog,
                        },
                    }
                    if _app.sync_version_to_nas(version_payload, nas_ip=nas_ip, username=nas_user, password=nas_pass, apk_path=apk_path, bin_path=bin_path, oled_bin_path=oled_bin_path):
                        logs.append("📡 Đã đồng bộ version.json & file nhị phân OTA sang máy chủ NAS")
                except Exception as e_nas:
                    logs.append(f"⚠️ Cảnh báo đồng bộ NAS: {e_nas}")

            return jsonify({
                "success": True,
                "logs": logs,
                "public_repo": two_repo_res.get("public_repo", ""),
                "apk_url": two_repo_res.get("apk_url", ""),
                "bin_url": two_repo_res.get("bin_url", ""),
                "oled_bin_url": two_repo_res.get("oled_bin_url", ""),
                "release_id": two_repo_res.get("release_id"),
                "html_url": two_repo_res.get("html_url", ""),
            })
        except Exception as e_2repo:
            logs.append(f"❌ Lỗi quy trình 2 Repo OTA: {str(e_2repo)}")
            return jsonify({"success": False, "error": str(e_2repo), "logs": logs}), 500
    gitea_token = storage_fn("get_token")("gitea_token") or settings.get("gitea_token", "")
    gitea_username = storage_fn("get_token")("gitea_username") or settings.get("gitea_username", "") or "nas152"
    gitea_password = storage_fn("get_token")("gitea_password") or settings.get("gitea_password", "") or "271000"
    gitea_server = settings.get("gitea_server", "").strip() or "http://192.168.1.114:3002"
    github_token = storage_fn("get_token")("github_token") or settings.get("github_token", "")

    gitea_auth = gitea_token if gitea_token else (gitea_username, gitea_password)

    if not github_token:
        logs.append("💡 Gợi ý: Nếu muốn đẩy Release lên cả GitHub, bạn hãy điền GitHub Token trong Cài Đặt (⚙️ Settings -> GitHub Token)")
    
    gitea_apk_url = ""
    gitea_bin_url = ""
    gitea_oled_bin_url = ""
    github_apk_url = ""
    github_bin_url = ""
    github_oled_bin_url = ""

    # Parse owner/repo from remotes or setting
    gitea_remote = project.get("gitea_remote", "")
    github_remote = project.get("github_remote", "")
    if local_path and is_git_repo(local_path):
        try:
            r_list = git_remote_list(local_path)
            for r_name, r_url in r_list:
                if not gitea_remote and ("gitea" in r_url.lower() or "3002" in r_url or "3000" in r_url or "nas152" in r_url.lower() or "vostore" in r_url.lower()):
                    gitea_remote = r_url
                if not github_remote and "github" in r_url.lower():
                    github_remote = r_url
                if not gitea_remote and not github_remote and r_name == "origin":
                    if "github" in r_url.lower(): github_remote = r_url
                    else: gitea_remote = r_url
        except Exception: pass

    def parse_owner_repo(url):
        if not url: return "", ""
        clean = url.rstrip("/").removesuffix(".git")
        if ":" in clean and not clean.startswith("http://") and not clean.startswith("https://"):
            clean = clean.split(":")[-1]
        parts = clean.split("/")
        if len(parts) >= 2:
            return parts[-2], parts[-1]
        return "", ""

    # File availability warnings & auto-fallback
    if apk_path and not os.path.exists(apk_path):
        detected = _app.find_release_assets(local_path)
        if detected.get("apk_path") and os.path.exists(detected["apk_path"]):
            logs.append(f"ℹ️ Tự động chuyển đường dẫn APK sang: {detected['apk_path']}")
            apk_path = detected["apk_path"]
        else:
            logs.append(f"⚠️ Không tìm thấy file APK tại: {apk_path}")
    bin_filename = os.path.basename(bin_path) if bin_path else "firmware.bin"
    oled_bin_filename = os.path.basename(oled_bin_path) if oled_bin_path else "firmware_secondary.bin"
    if oled_bin_path and bin_path and bin_filename == oled_bin_filename:
        oled_bin_filename = f"secondary_{oled_bin_filename}"

    if bin_path and not os.path.exists(bin_path):
        logs.append(f"⚠️ Không tìm thấy file Firmware BIN tại: {bin_path}")
    if oled_bin_path and not os.path.exists(oled_bin_path):
        logs.append(f"⚠️ Không tìm thấy file Firmware phụ BIN tại: {oled_bin_path}")

    # 2. Release on Gitea
    if gitea_auth and gitea_server:
        owner, repo = parse_owner_repo(gitea_remote)
        if not owner or not repo:
            owner, repo = "nas152", "Tdriver"
        
        rel = _app.create_gitea_release(gitea_auth, gitea_server, owner, repo, tag_name, release_name, changelog)
        if rel:
            rel_id = rel.get("id")
            logs.append(f"✅ Đã tạo Release trên Gitea NAS (ID {rel_id})")
            if apk_path and os.path.exists(apk_path):
                asset, err = _app.upload_gitea_asset(gitea_auth, gitea_server, owner, repo, rel_id, apk_path, custom_name=os.path.basename(apk_path))
                if asset:
                    gitea_apk_url = asset.get("browser_download_url", "")
                    logs.append(f"📦 Đã đính kèm Android APK lên Gitea Release: {gitea_apk_url}")
                else:
                    logs.append(f"❌ Lỗi upload APK lên Gitea Release: {err or 'Lỗi không xác định'}")
            if bin_path and os.path.exists(bin_path):
                asset, err = _app.upload_gitea_asset(gitea_auth, gitea_server, owner, repo, rel_id, bin_path, custom_name=bin_filename)
                if asset:
                    gitea_bin_url = asset.get("browser_download_url", "")
                    logs.append(f"📦 Đã đính kèm Firmware BIN ({bin_filename}) lên Gitea Release: {gitea_bin_url}")
                else:
                    logs.append(f"❌ Lỗi upload Firmware BIN ({bin_filename}) lên Gitea Release: {err or 'Lỗi không xác định'}")
            if oled_bin_path and os.path.exists(oled_bin_path):
                asset, err = _app.upload_gitea_asset(gitea_auth, gitea_server, owner, repo, rel_id, oled_bin_path, custom_name=oled_bin_filename)
                if asset:
                    gitea_oled_bin_url = asset.get("browser_download_url", "")
                    logs.append(f"📦 Đã đính kèm Firmware phụ BIN ({oled_bin_filename}) lên Gitea Release: {gitea_oled_bin_url}")
                else:
                    logs.append(f"❌ Lỗi upload Firmware phụ BIN ({oled_bin_filename}) lên Gitea Release: {err or 'Lỗi không xác định'}")
        else:
            logs.append(f"⚠️ Không thể tạo/tìm Release trên Gitea cho repo {owner}/{repo}")

    # 3. Release on GitHub
    if github_token:
        owner, repo = parse_owner_repo(github_remote)
        if owner and repo:
            rel = _app.create_github_release(github_token, owner, repo, tag_name, release_name, changelog)
            if rel:
                rel_id = rel.get("id")
                logs.append(f"✅ Release GitHub Sẵn Sàng (ID {rel_id})")
                if apk_path and os.path.exists(apk_path):
                    asset, err = _app.upload_github_asset(github_token, owner, repo, rel_id, apk_path, custom_name=os.path.basename(apk_path))
                    if asset:
                        github_apk_url = asset.get("browser_download_url", "")
                        logs.append(f"📦 Đã upload APK lên GitHub: {github_apk_url}")
                    else:
                        logs.append(f"❌ Lỗi upload APK lên GitHub Release: {err or 'Lỗi không xác định'}")
                if bin_path and os.path.exists(bin_path):
                    asset, err = _app.upload_github_asset(github_token, owner, repo, rel_id, bin_path, custom_name=bin_filename)
                    if asset:
                        github_bin_url = asset.get("browser_download_url", "")
                        logs.append(f"📦 Đã upload Firmware BIN ({bin_filename}) lên GitHub: {github_bin_url}")
                    else:
                        logs.append(f"❌ Lỗi upload Firmware BIN ({bin_filename}) lên GitHub Release: {err or 'Lỗi không xác định'}")
                if oled_bin_path and os.path.exists(oled_bin_path):
                    asset, err = _app.upload_github_asset(github_token, owner, repo, rel_id, oled_bin_path, custom_name=oled_bin_filename)
                    if asset:
                        github_oled_bin_url = asset.get("browser_download_url", "")
                        logs.append(f"📦 Đã upload Firmware phụ BIN ({oled_bin_filename}) lên GitHub: {github_oled_bin_url}")
                    else:
                        logs.append(f"❌ Lỗi upload Firmware phụ BIN ({oled_bin_filename}) lên GitHub Release: {err or 'Lỗi không xác định'}")
                if extra_files and isinstance(extra_files, list):
                    for ef in extra_files:
                        ef_p = ef.get("path", "").strip() if isinstance(ef, dict) else str(ef).strip()
                        ef_lbl = ef.get("label", "").strip() if isinstance(ef, dict) else ""
                        if ef_p and os.path.exists(ef_p):
                            ef_name = os.path.basename(ef_p)
                            asset, err = _app.upload_github_asset(github_token, owner, repo, rel_id, ef_p, custom_name=ef_name)
                            if asset:
                                logs.append(f"📦 Đã upload file bổ sung ({ef_name} - {ef_lbl or 'Tùy chọn'}) lên GitHub: {asset.get('browser_download_url')}")
                            else:
                                logs.append(f"❌ Lỗi upload file bổ sung ({ef_name}) lên GitHub: {err or 'Lỗi'}")
            else:
                logs.append(f"⚠️ Không thể tạo/tìm Release trên GitHub cho repo {owner}/{repo}")

    # 4. Update final asset URLs inside version.json and push
    # Ưu tiên URL NAS trực tiếp HTTPS (hoặc GitHub nếu có cấu hình)
    nas_apk_url = "https://alert.nas152.duckdns.org/downloads/app-debug.apk"
    nas_bin_url = "https://alert.nas152.duckdns.org/downloads/firmware.bin"
    nas_oled_bin_url = "https://alert.nas152.duckdns.org/downloads/firmware_oled.bin"

    final_apk_url = github_apk_url or nas_apk_url if (apk_path and os.path.exists(apk_path)) else (gitea_apk_url or "")
    final_bin_url = github_bin_url or nas_bin_url if (bin_path and os.path.exists(bin_path)) else (gitea_bin_url or "")
    final_oled_bin_url = github_oled_bin_url or nas_oled_bin_url if (oled_bin_path and os.path.exists(oled_bin_path)) else (gitea_oled_bin_url or final_bin_url)
    
    if local_path and os.path.exists(local_path):
        version_data = {
            "app": {
                "versionCode": int(app_ver_code),
                "versionName": tag_name.lstrip("v"),
                "apkUrl": final_apk_url,
                "apkName": os.path.basename(apk_path) if apk_path else "",
                "changelog": changelog
            },
            "firmware": {
                "versionCode": int(fw_ver_code),
                "versionName": tag_name.lstrip("v"),
                "binUrl": final_bin_url,
                "binName": bin_filename if bin_path else "firmware.bin",
                "secondaryBinUrl": final_oled_bin_url if oled_bin_path else "",
                "secondaryBinName": oled_bin_filename if oled_bin_path else "",
                "oledBinUrl": final_oled_bin_url,
                "changelog": changelog
            },
            "firmware_oled": {
                "versionCode": int(fw_ver_code),
                "versionName": tag_name.lstrip("v"),
                "binUrl": final_oled_bin_url,
                "binName": oled_bin_filename if oled_bin_path else "firmware_oled.bin",
                "changelog": changelog
            },
            "assets": []
        }
        if extra_files and isinstance(extra_files, list):
            for ef in extra_files:
                ef_p = ef.get("path", "").strip() if isinstance(ef, dict) else str(ef).strip()
                ef_lbl = ef.get("label", "").strip() if isinstance(ef, dict) else ""
                if ef_p and os.path.exists(ef_p):
                    version_data["assets"].append({
                        "name": os.path.basename(ef_p),
                        "label": ef_lbl or os.path.basename(ef_p),
                        "path": ef_p
                    })
        v_path = os.path.join(local_path, "version.json")
        with open(v_path, "w", encoding="utf-8") as f:
            json.dump(version_data, f, ensure_ascii=False, indent=2)
        logs.append("📄 Đã cập nhật URL chính thức vào version.json")
        
        try:
            git_stage_file(local_path, "version.json")
            git_commit(local_path, f"chore(ota): update release asset URLs in version.json for {tag_name}")
            git_push(local_path)
            logs.append("🚀 Đã push version.json hoàn chỉnh lên tất cả Remote Git")
        except Exception:
            pass

        # Sync version.json và toàn bộ file APK/BIN trực tiếp sang NAS Fusion Engine nếu bật
        if sync_nas:
            try:
                nas_ip = settings.get("nas_ip", "192.168.1.114")
                nas_user = settings.get("nas_user", "nas152")
                nas_pass = storage_fn("get_token")("nas_password") or settings.get("nas_password", "271000")
                if _app.sync_version_to_nas(version_data, nas_ip=nas_ip, username=nas_user, password=nas_pass, apk_path=apk_path, bin_path=bin_path, oled_bin_path=oled_bin_path):
                    logs.append("📡 Đã đồng bộ version.json & file nhị phân OTA sang máy chủ NAS (https://alert.nas152.duckdns.org)")
            except Exception as e:
                logs.append(f"⚠️ Cảnh báo đồng bộ NAS: {e}")
        else:
            logs.append("ℹ️ Đã bỏ qua bước đồng bộ trực tiếp lên máy chủ NAS theo tùy chọn người dùng.")

    return jsonify({"success": True, "logs": logs, "apk_url": final_apk_url, "bin_url": final_bin_url, "oled_bin_url": final_oled_bin_url})


import threading as _threading

_STATUS_CACHE: dict[str, tuple[float, dict]] = {}
_STATUS_CACHE_LOCK = _threading.Lock()
_STATUS_CACHE_TTL = 15.0

