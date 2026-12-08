# 04 — Danh sách Tác vụ Triển khai (Implementation Tasks)

Các tác vụ được sắp xếp theo thứ tự phụ thuộc để đảm bảo code luôn chạy được và test pass sau từng giai đoạn.

---

## Giai đoạn 1: Tái cấu trúc Backend (`gsm/routes/` & Độ tin cậy)
- [ ] **T1.1:** Tạo package `gsm/routes/__init__.py` và module dùng chung `gsm/routes/common.py` (cache `_STATUS_CACHE`, helper `_find_project`, `_new_id`, `_now_iso`, proxy tra cứu `app.*` để giữ tương thích `@patch("app.*")`).
- [ ] **T1.2:** Tách `gsm/routes/dialogs.py` (`/api/dialogs/select-folder`) và `gsm/routes/settings.py` (`/api/settings`, `/api/gitea/repos`, `/api/github/repos` với `timeout=5` và xử lý `offline: true` khi mất mạng).
- [ ] **T1.3:** Tách `gsm/routes/projects.py` (`/api/projects*`, `/open`, `/create-remote`, `/setup-multipush`, `/reveal-file` với path traversal guard).
- [ ] **T1.4:** Tách `gsm/routes/git_ops.py` (`/status`, `/commits`, `/git/<cmd>`, `/stage-all-stream`, `/diff-detail`, `/archive-zip`, `/api/git/archive-zip`, `/api/git/author`, `/api/git/saved-authors`).
- [ ] **T1.5:** Tách `gsm/routes/ota.py` (`/toggle-ota`, `/ota-config`, `/ota-detect`, `/ota-release`, `/release-ota`, `/waze-ota-release`, `/gitea-release`, `/github-release`, `/init-ota-template`).
- [ ] **T1.6:** Cập nhật `app.py` chỉ còn entry point, đăng ký Blueprints qua `register_blueprints(app)` và giữ các symbol proxy cần thiết. Kiểm tra `pytest` pass 100%.

## Giai đoạn 2: Hệ thống Giao diện Mới (CSS Design Tokens & Layout)
- [ ] **T2.1:** Tạo `static/css/tokens.css` định nghĩa bảng màu **Pro Developer Dark** (mặc định) và **Light Mode** (`[data-theme="light"]`), font UI & monospace `tabular-nums`, spacing, radius, shadow.
- [ ] **T2.2:** Tạo `static/css/layout.css` cho Topbar 48px, Sidebar thu gọn/kéo giãn, Resizable split panes, Status bar.
- [ ] **T2.3:** Tạo `static/css/components.css` cho Buttons, Project Cards, Badges (`ahead/behind`, `Offline`), Accordion Staged/Unstaged, Diff Viewer (Unified & Split), Commit Graph, Modals, Command Palette (`Ctrl+K`), OTA Stepper Cards, Toast.
- [ ] **T2.4:** Cập nhật `static/css/style.css` làm entry CSS import 3 file trên.

## Giai đoạn 3: Kiến trúc Frontend ES Modules (`static/js/`)
- [ ] **T3.1:** Tạo `static/js/icons.js` chứa bộ Lucide SVG icons nội bộ (offline-first) và helper `iconSvg(name, size)`.
- [ ] **T3.2:** Tạo `static/js/api.js` (wrapper `api()`, SSE stream helper, bộ phân tích lỗi Git thông minh kèm gợi ý).
- [ ] **T3.3:** Tạo `static/js/state.js` (quản lý theme Dark/Light, lưu `localStorage`, kích thước sidebar/panes).
- [ ] **T3.4:** Tạo `static/js/diff_viewer.js` (chuyển đổi Unified / Split side-by-side, ngưỡng bảo vệ `> 2000` dòng hoặc binary với nút "Vẫn hiển thị toàn bộ").
- [ ] **T3.5:** Tạo `static/js/command_palette.js` (phím tắt `Ctrl+K`, tìm nhanh dự án, nhánh, tab, lệnh Git).
- [ ] **T3.6:** Tái cấu trúc `static/js/app.js` thành ES module gọn gàng kết nối toàn bộ state, API, actions, OTA & UI mới.

## Giai đoạn 4: Tái cấu trúc Templates (`templates/`)
- [ ] **T4.1:** Cập nhật `templates/base.html` nạp `<script type="module" src="...">`, áp dụng theme sớm tránh flash sáng, giữ Vue 3 & `@gitgraph/js`.
- [ ] **T4.2:** Tách `templates/index.html` thành các partials: `sidebar.html`, `dashboard.html`, `workspace.html`, `command_palette.html`, cập nhật icon SVG trong `add_modal.html`, `create_remote_modal.html`, `settings_modal.html`.

## Giai đoạn 5: Kiểm thử & Nghiệm thu (Converge)
- [ ] **T5.1:** Chạy `ruff check --select F,E9 app.py gsm tests release_ota.py` (0 lỗi).
- [ ] **T5.2:** Chạy `node --check` trên tất cả file trong `static/js/` (0 lỗi).
- [ ] **T5.3:** Chạy `pytest -v` toàn bộ test suite (100% pass).
- [ ] **T5.4:** Đối chiếu từng mục trong `.specs/01_SPEC.md` và `.specs/03_CHECKLIST.md` trước khi báo cáo hoàn thành.
