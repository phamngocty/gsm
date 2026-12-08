# 03 — Tiêu chí Nghiệm thu (Acceptance Checklist)

Mỗi tiêu chí dưới đây là **Pass / Fail** nhị phân. Dự án chỉ được nghiệm thu khi **100%** tiêu chí đạt **PASS**.

---

## A. Kiến trúc Backend & Tương thích API
- [ ] **AC-BE-01:** `app.py` chỉ đóng vai trò entry point + đăng ký 5 Blueprints trong `gsm/routes/` (`projects`, `git_ops`, `ota`, `settings`, `dialogs`), không chứa định nghĩa route trực tiếp tràn lan.
- [ ] **AC-BE-02:** Tất cả các route cũ (`/api/projects*`, `/api/settings`, `/api/git/*`, `/api/gitea/repos`, `/api/github/repos`, `/api/dialogs/select-folder`, `/api/projects/<id>/ota-*`, `/api/projects/<id>/waze-ota-release`, `/api/projects/<id>/archive-zip`, `/api/git/archive-zip`) giữ nguyên URL, HTTP method và JSON response contract.
- [ ] **AC-BE-03:** Toàn bộ 37 unit tests hiện có trong `tests/` chạy pass 100% không cần sửa assertion để chiều theo code mới.

## B. An toàn, Bảo mật & Xử lý Lỗi (Edge Cases & Fault Handling)
- [ ] **AC-SEC-01:** `POST /api/projects/<id>/reveal-file` chặn path traversal (`../`, đường dẫn tuyệt đối ngoài repo) bằng HTTP `400`, trả `404` nếu file không tồn tại, và mở Explorer/Finder hợp lệ nếu file nằm trong repo.
- [ ] **AC-SEC-02:** Mọi lệnh `subprocess.run` trong `app.py` và `gsm/` đều có tham số `timeout` hợp lý; không có `bare except:`.
- [ ] **AC-NET-01:** Khi GitHub hoặc Gitea NAS mất kết nối / vượt quá timeout (`5s`), `/api/github/repos` và `/api/gitea/repos` trả về phản hồi có cấu trúc (`offline: true`, thông báo rõ ràng) thay vì treo hoặc crash server.
- [ ] **AC-GIT-01:** Mass Delete Guard tiếp tục chặn commit xóa hàng loạt file trừ khi người dùng xác nhận `allow_mass_delete=true`.

## C. Giao diện Mới & Trải nghiệm Người dùng (UI/UX Redesign)
- [ ] **AC-UI-01 (Zero-Build):** Ứng dụng nạp thành công qua `GET /` với Flask + Vue 3 ES Modules mà không cần bước build Node.js/Vite; tất cả file CSS (`tokens.css`, `layout.css`, `components.css`, `style.css`) và JS (`icons.js`, `api.js`, `state.js`, `command_palette.js`, `diff_viewer.js`, `app.js`) trả về HTTP `200`.
- [ ] **AC-UI-02 (Theme Dark/Light):** Có nút chuyển đổi giữa **Dark Mode** (mặc định) và **Light Mode**, lưu trạng thái vào `localStorage` và áp dụng `data-theme="light"` lên `<html>`.
- [ ] **AC-UI-03 (SVG Icons):** Các thành phần điều hướng chính (Sidebar, Topbar, Workspace tabs, Toolbar actions) dùng SVG icon từ `icons.js` (Lucide style) hoạt động hoàn toàn offline, thay thế các emoji điều hướng thô.
- [ ] **AC-UI-04 (Command Palette):** Nhấn `Ctrl+K` (hoặc nút trên Topbar) mở Command Palette, cho phép lọc và chuyển nhanh dự án, tab, nhánh hoặc chạy lệnh Git (`Fetch`, `Pull`, `Push`, `Stage All`, `Toggle Theme`).
- [ ] **AC-UI-05 (Diff Viewer & Guard):** Hỗ trợ chuyển đổi chế độ **Unified** và **Split (Side-by-Side)**; nếu diff vượt quá `2.000` dòng hoặc là file nhị phân, hiển thị cảnh báo bảo vệ kèm nút **"Vẫn hiển thị toàn bộ"** thay vì làm đơ trình duyệt.
- [ ] **AC-UI-06 (Workspace & OTA):** Phân tách rõ *Staged* / *Unstaged*, hỗ trợ `Ctrl+Enter` để commit, và tab **Phát hành & OTA** hiển thị đầy đủ Auto-Detect, Dual-Repo OTA, TYMAP Waze OTA, NAS Sync theo bố cục thẻ từng bước rõ ràng.
- [ ] **AC-UI-07 (HTML/JS Integrity):** Mọi `getElementById`, inline handler, và đường dẫn `/api/*` gọi trong Frontend đều khớp 100% với ID/route tồn tại trong Backend và HTML templates.

## D. Chất lượng Mã nguồn & Kiểm thử
- [ ] **AC-QA-01:** `ruff check --select F,E9 app.py gsm tests release_ota.py` đạt **0 lỗi**.
- [ ] **AC-QA-02:** `node --check` trên tất cả file JS trong `static/js/` đạt **0 lỗi cú pháp**.
- [ ] **AC-QA-03:** Toàn bộ test suite (`pytest -v`, bao gồm cả `tests/test_ui_and_routes.py` mới) đạt **100% PASS**.
