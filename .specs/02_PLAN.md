# 02 — Kế hoạch Kiến trúc & Triển khai (Architecture & Technical Plan)

## 1. Công nghệ & Thư viện
- **Backend:** Python 3.13 + Flask 3.1.0 + `requests` 2.32.3 + `keyring` 25.6.0 + `flask-cors` 5.0.1 (từ `requirements.txt`).
- **Frontend (Zero-Build):** Jinja2 templates + Vue 3 (`vue.global.prod.js`) + ES Modules thuần trình duyệt (`<script type="module">`) + CSS Design Tokens (`variables.css`) + SVG Icon Registry cục bộ (`static/js/icons.js`, phong cách Lucide 1.5px stroke).
- **Testing & Quality:** `pytest` (tập trung `tests/` qua `pytest.ini`), `ruff` (lint Python), `node --check` (kiểm tra cú pháp JS).

---

## 2. Cấu trúc Thư mục Mục tiêu

```text
gsm/
├── app.py                          # Entry point Flask, đăng ký Blueprints & giữ alias tương thích cho tests
├── gsm/
│   ├── __init__.py
│   ├── config.py                   # Hằng số cấu hình (APP_NAME, APP_VERSION, DEFAULT_PORT, DATA_DIR)
│   ├── storage.py                  # Đọc/ghi projects.json, settings.json, keyring tokens, author profiles
│   ├── git_utils.py                # Wrapper lệnh Git CLI (status, stage, commit, graph, diff, conflict, archive...)
│   ├── api_utils.py                # GitHub & Gitea REST API clients + upload_or_update_github_file
│   ├── ota_utils.py                # Auto-detect APK/BIN/Waze, Dual-Repo OTA, Waze OTA, NAS SFTP sync
│   └── routes/                     # [MỚI] Tách Flask Blueprints từ app.py
│       ├── __init__.py             # register_blueprints(app)
│       ├── projects.py             # /api/projects*, /open, /create-remote, /setup-multipush, /reveal-file
│       ├── git_ops.py              # /api/projects/<id>/status, /commits, /git/<cmd>, /stage-all-stream, /diff-detail, /archive-zip, /api/git/*
│       ├── ota.py                  # /api/projects/<id>/toggle-ota, /ota-config, /ota-detect, /ota-release, /waze-ota-release, /gitea-release, /github-release, /init-ota-template
│       ├── settings.py             # /api/settings, /api/gitea/repos, /api/github/repos
│       └── dialogs.py              # /api/dialogs/select-folder
├── static/
│   ├── css/
│   │   ├── tokens.css              # [MỚI] Design tokens Dark (default) & Light ([data-theme="light"])
│   │   ├── layout.css              # [MỚI] Topbar, Sidebar, Resizable Split Panes, Statusbar
│   │   ├── components.css          # [MỚI] Buttons, Cards, Modals, Command Palette, Diff Viewer, Commit Graph, Toast
│   │   └── style.css               # Entry CSS (@import tokens, layout, components)
│   └── js/
│       ├── icons.js                # [MỚI] Bộ Lucide SVG icons nội bộ (offline-first, helper renderIcon)
│       ├── api.js                  # [MỚI] Fetch wrapper, SSE stream helper, thông báo lỗi Git thông minh
│       ├── state.js                # [MỚI] Reactive state & theme/layout persistence (localStorage)
│       ├── command_palette.js      # [MỚI] Logic tìm kiếm & thực thi nhanh Command Palette (Ctrl+K)
│       ├── diff_viewer.js          # [MỚI] Logic parse diff Unified/Split + ngưỡng cảnh báo >2000 dòng
│       └── app.js                  # Root Vue 3 app lắp ghép các module
├── templates/
│   ├── base.html                   # Nạp theme attribute, CSS, Vue 3, icons/module scripts
│   ├── index.html                  # Khung chính gọn gàng, gọi các partials
│   └── partials/
│       ├── sidebar.html            # [MỚI] Sidebar điều hướng + danh sách nhánh
│       ├── dashboard.html          # [MỚI] Trang chủ, Clone, Create Repo, Gitea/GitHub Browse
│       ├── workspace.html          # [MỚI] Không gian làm việc Git (Changes, Diff, Graph, Branches, Tags, Files, OTA)
│       ├── command_palette.html    # [MỚI] Modal Command Palette (Ctrl+K)
│       ├── add_modal.html
│       ├── create_remote_modal.html
│       └── settings_modal.html
└── tests/
    ├── test_gsm_features.py
    ├── test_api_utils_web.py
    └── test_ui_and_routes.py       # [MỚI] Test cho Blueprints, reveal-file, offline timeout, diff safety, theme/HTML contracts
```

---

## 3. Thiết kế Chi tiết Backend (`gsm/routes/` & `app.py`)

### 3.1. Tách Blueprint & Tương thích Ngược
- Các route hiện có trong `app.py` được chuyển vào 5 Blueprint tương ứng trong `gsm/routes/`:
  - `projects_bp`, `git_ops_bp`, `ota_bp`, `settings_bp`, `dialogs_bp`.
- **Chiến lược tương thích test:** Các test hiện tại dùng `@patch("app.load_projects")`, `@patch("app.publish_waze_ota")`, `@patch("app.subprocess.Popen")`, v.v. Do đó:
  - Các route trong `gsm/routes/*.py` khi gọi các hàm hay được mock (`load_projects`, `save_projects`, `publish_waze_ota`, `publish_two_repo_ota`, `find_release_assets`, `sync_version_to_nas`, `subprocess`, ...) sẽ tra cứu qua `import app as _app` (hoặc giữ helper proxy trên `app.py`) để `@patch("app.<symbol>")` tiếp tục có hiệu lực 100%.

### 3.2. Bảo mật & Độ tin cậy
- **Path Traversal Guard:** Mọi API thao tác file (`reveal-file`, `git_read_file`, OTA paths) đều chuẩn hóa bằng `Path.resolve().relative_to(project_root)`.
- **Timeouts:**
  - Các lệnh Git cục bộ: `timeout=30` (riêng `clone`/`fetch`/`push` từ xa: `timeout=60..120`, Gradle build: `timeout=600`).
  - Các API thăm dò danh sách repo GitHub/Gitea (`/api/github/repos`, `/api/gitea/repos`): `timeout=5` giây, trả JSON `{success: false, offline: true, error: "..."}` khi mất mạng hoặc timeout để Dashboard không bị treo.
- **Status Cache:** Giữ `_STATUS_CACHE` (TTL ngắn) trong một helper dùng chung (`gsm/routes/projects.py` hoặc `app.py`).

---

## 4. Thiết kế Giao diện Mới (UI/UX Redesign)

### 4.1. Hệ thống Màu & Typography (`tokens.css`)
- **Dark Mode (Mặc định — Slate/Obsidian Developer):**
  - `--bg-app: #0d1117`, `--bg-sidebar: #161b22`, `--bg-surface: #1c2128`, `--bg-elevated: #22272e`, `--bg-hover: #2d333b`
  - `--border-subtle: #30363d`, `--border-strong: #444c56`
  - `--text-primary: #e6edf3`, `--text-secondary: #8b949e`, `--text-muted: #6e7681`
  - `--accent: #6366f1` (Indigo sắc nét), `--accent-hover: #4f46e5`, `--accent-soft: rgba(99,102,241,0.14)`
  - Semantic Git colors: `--git-added: #3fb950`, `--git-modified: #d29922`, `--git-deleted: #f85149`, `--git-renamed: #58a6ff`
- **Light Mode (`[data-theme="light"]`):**
  - `--bg-app: #f6f8fa`, `--bg-sidebar: #ffffff`, `--bg-surface: #ffffff`, `--bg-hover: #f3f4f6`, `--border-subtle: #d0d7de`, `--text-primary: #1f2328`.
- **Typography:** Font UI `Inter, 'Segoe UI', system-ui, sans-serif`; Font Code `'Cascadia Code', 'JetBrains Mono', Consolas, monospace` với `font-variant-numeric: tabular-nums` cho số dòng diff và commit hash.

### 4.2. Bố cục & Trải nghiệm Chính
1. **Topbar gọn (48px):** Logo + Breadcrumb (`GSM / Tên dự án / Nhánh`), nút **Command Palette (`Ctrl+K`)**, chỉ báo trạng thái GitHub/Gitea (click để mở Settings), nút **Chuyển Dark/Light Mode**, nút Refresh & Settings.
2. **Sidebar có thể thu gọn / kéo rộng:** Điều hướng chính (Trang chủ, Clone, Tạo repo, Kho Gitea, Kho GitHub) + danh sách **Dự án gần đây / Nhánh hiện tại** để chuyển nhanh 1 click.
3. **Dashboard hiện đại:**
   - Thanh thống kê nhanh (Tổng dự án, Có thay đổi chưa commit, Xung đột, Trạng thái GitHub/Gitea).
   - Grid thẻ dự án gọn: thanh viền trái thể hiện trạng thái, badge nhánh + ahead/behind (`↑2 ↓1`), tag remote (`GitHub`, `Gitea`, `Local`), nút thao tác nhanh khi hover (Mở Fork, Mở thư mục).
4. **Workspace 3 vùng linh hoạt (Resizable):**
   - **Tab bar sạch với SVG icons:** `Thay đổi (Changes)`, `Lịch sử & Đồ thị (Graph)`, `Nhánh & Tag`, `Tệp tin (Files)`, `Phát hành & OTA`.
   - **Tab Changes:** Cột trái chia 2 accordion rõ ràng (*Staged Changes* và *Changes / Untracked*) + hộp Commit ở dưới cùng (`Ctrl+Enter` để commit, nút *Stage All* có progress bar, checkbox *Auto-push*); Cột phải là **Diff Viewer** có nút chuyển **Unified / Split**, số dòng 2 cột, nút *Accept Ours / Theirs* khi conflict, và cảnh báo bảo vệ khi file > 2.000 dòng.
   - **Tab OTA Center:** Chia thành các thẻ bước rõ ràng: *(1) Nhận diện tài sản & Đường dẫn*, *(2) Cấu hình Repo 2 (Public)*, *(3) Tùy chọn Build & Sync NAS*, *(4) Thao tác Phát hành & Log kết quả*; tách riêng card **TYMAP Waze OTA** gọn gàng.
5. **Command Palette (`Ctrl+K`):** Modal tìm kiếm tức thì dự án, nhánh, tab và lệnh Git (`Fetch`, `Pull`, `Push`, `Stash`, `Toggle Theme`).

---

## 5. Chiến lược Triển khai An toàn
1. Giữ nguyên mọi JSON payload contract của các API hiện tại để không phá vỡ bất kỳ client/test nào.
2. Di chuyển dần từng nhóm route sang `gsm/routes/` và giữ proxy trên `app.py` để `pytest` cũ chạy qua ở mọi bước.
3. Tách CSS/JS/HTML theo partial mà không đổi hành vi nghiệp vụ Git/OTA đã kiểm chứng.
