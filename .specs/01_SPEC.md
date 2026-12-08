# 01 — Đặc tả Yêu cầu Chức năng (Functional Specification)

**Dự án:** Git Smart Manager (GSM) — Nâng cấp Kiến trúc, Sửa lỗi & Thiết kế lại Giao diện (UI/UX Redesign)  
**Phiên bản mục tiêu:** v3.0.0  
**Bản backup an toàn:** `C:\Users\phamn\Documents\PlatformIO\gsm_backup_20261206.zip`

---

## 1. Mục tiêu tổng quát
Nâng cấp toàn diện **Git Smart Manager (GSM)** từ công cụ quản lý Git/OTA hiện tại thành một ứng dụng web cục bộ (localhost) hiện đại, ổn định, dễ bảo trì, với trải nghiệm người dùng tương đương các Git client chuyên nghiệp (Fork, GitHub Desktop, Linear), đồng thời **bảo toàn 100% các tính năng Git, Dual-Repo OTA, Waze OTA và NAS Sync đang có**.

---

## 2. Phạm vi & Yêu cầu Chức năng (Functional Requirements)

### 2.1. Quản lý Dự án & Điều hướng (Dashboard & Workspace)
1. **Trang chủ (Dashboard):**
   - Hiển thị danh sách dự án local dưới dạng thẻ/bảng rõ ràng: Tên dự án, đường dẫn, nhánh hiện tại, trạng thái thay đổi (clean / modified / conflict), số commit ahead/behind, và các remote đã kết nối (GitHub, Gitea, Local).
   - Bộ lọc nhanh theo tên/đường dẫn/trạng thái và tìm kiếm tức thì.
   - Truy cập nhanh kho từ xa: **Kho Gitea** và **Kho GitHub** (xem danh sách, tìm kiếm, clone 1-click).
   - Thao tác nhanh: Thêm thư mục có sẵn, Clone repository từ URL, Tạo repository mới (Local / GitHub / Gitea / Dual-Push), Mở thư mục trong Explorer/Fork.
2. **Bảng lệnh nhanh (Command Palette — `Ctrl+K`):**
   - Cho phép tìm và chuyển nhanh giữa các dự án, chuyển tab chức năng, chuyển nhánh, hoặc kích hoạt các lệnh Git phổ biến (Fetch, Pull, Push, Stage All, Stash) bằng bàn phím.

### 2.2. Không gian làm việc Git (Repository Workspace)
Khi chọn một dự án, giao diện làm việc chia khu vực rõ ràng, hỗ trợ kéo giãn kích thước panel:
1. **Thanh trạng thái & Thanh công cụ trên cùng (Workspace Header):**
   - Hiển thị tên dự án, nhánh hiện tại (hoặc cảnh báo Detached HEAD), bộ chọn nhanh nhánh, trạng thái ahead/behind.
   - Các nút thao tác chính: **Fetch**, **Pull**, **Push / Push All**, **Stash**, **Mở Explorer / Fork**, **Làm mới**.
   - Chỉ báo kết nối GitHub / Gitea rõ ràng.
2. **Thay đổi cục bộ & Commit (Changes & Staging):**
   - Phân tách rõ 2 danh sách: **Staged Changes** và **Unstaged / Untracked / Conflicted**.
   - Hỗ trợ Stage / Unstage từng file hoặc tất cả (`Stage All` có thanh tiến trình realtime cho repo lớn).
   - Bảo vệ chống xóa hàng loạt (`Mass Delete Guard`): cảnh báo và yêu cầu xác nhận khi commit có số lượng lớn file bị xóa bất thường.
   - Khung nhập Commit message + Description, hỗ trợ phím tắt `Ctrl+Enter` để commit, tùy chọn **Tự động Push sau khi Commit**, và **Tự động mở khóa `.git/index.lock`** khi bị kẹt.
   - Menu chuột phải trên từng file: Stage/Unstage, Discard changes, Xem Diff, Mở vị trí file trong Explorer (`reveal-file`).
3. **Trình xem Diff & Giải quyết xung đột (Diff & Conflict Resolver):**
   - Hỗ trợ xem diff theo hunk với màu sắc rõ ràng (thêm/xóa/số dòng), chuyển đổi chế độ **Unified** và **Split (Side-by-Side)**.
   - Khi có merge conflict: hiển thị danh sách file xung đột và cho phép chọn nhanh **Accept Ours / Accept Theirs** hoặc mở file xử lý.
4. **Lịch sử & Đồ thị Commit (History & Commit Graph):**
   - Hiển thị đồ thị nhánh trực quan (branch lanes, tag badges, author avatar/initials, thời gian, short hash).
   - Khi chọn một commit: xem chi tiết thông điệp, danh sách file thay đổi, checkout commit, hoặc tạo nhánh mới từ commit đó.
5. **Nhánh, Tag, Remote, Stash & Cây thư mục (Branches, Tags, Remotes, Stash, Files):**
   - Quản lý đầy đủ: Tạo/Chuyển/Xóa/Merge nhánh; Tạo/Xóa/Push Tag; Thêm/Xóa/Cấu hình Multi-Push Remote; Push/Pop/Drop Stash; Duyệt cây thư mục repo, xem nội dung file và xuất file nén `.zip` (`archive-zip`).
6. **Cấu hình Tác giả Git (Author Profiles):**
   - Xem và đổi `user.name` / `user.email` (Local repo hoặc Global), lưu và chọn nhanh danh sách hồ sơ tác giả đã lưu.

### 2.3. Quản lý Phát hành & OTA (Release & OTA Center)
Bảo toàn đầy đủ và tổ chức lại giao diện luồng phát hành theo từng bước rõ ràng:
1. **Tự động nhận diện tài sản (Auto-Detect):**
   - Quét APK Android, Firmware `.bin` chính/phụ, file bổ sung (`extra_files`), và nhận diện cấu hình **TYMAP Waze OTA** (`waze/tymap_waze_ota.json`) tách biệt không lẫn với APK chính.
2. **Lưu cấu hình OTA theo từng dự án:**
   - Tự động lưu đường dẫn APK, BIN chính, BIN phụ, danh sách file mở rộng và URL Repo Public (Repo 2).
3. **Các chế độ phát hành:**
   - **GitHub Release / Gitea Release** đơn lẻ.
   - **Phát hành OTA Kiến trúc 2 Repo:** Repo 1 (nguồn riêng tư) → Repo 2 (public `/docs` + `version.json` + GitHub Release Assets), tùy chọn đồng bộ `build.gradle.kts`, tự động build APK, đồng bộ NAS Fusion Engine.
   - **Phát hành TYMAP Waze OTA:** Build & ký lại APK Waze (tùy chọn), tạo GitHub Release và đồng bộ `tymap_waze_ota.json` lên Repo 2.
   - **Khởi tạo mẫu OTA (`init-ota-template`)** cho dự án mới.
4. **Nhật ký phát hành (Release Logs):**
   - Hiển thị tiến trình và kết quả từng bước rõ ràng, có link mở trực tiếp Release vừa tạo.

### 2.4. Cài đặt & Bảo mật (Settings & Reliability)
1. **Cài đặt hệ thống:** Quản lý GitHub Token, Gitea URL & Token/Basic Auth (lưu an toàn qua Windows Credential Manager / `keyring`), đường dẫn Fork, chu kỳ tự động làm mới, chọn giao diện **Dark / Light Mode**.
2. **Độ tin cậy & An toàn:**
   - Mọi lệnh hệ thống (`git`, `gradle`, `powershell`) đều có `timeout` rõ ràng, không làm treo server.
   - Mọi API thao tác file đều kiểm tra path traversal trong phạm vi thư mục dự án.
   - Thông báo lỗi thân thiện bằng tiếng Việt kèm gợi ý xử lý cho các lỗi Git phổ biến (lỗi push file >100MB, secret scanning, non-fast-forward, auth fail).

---

## 3. Yêu cầu Phi chức năng (Non-Functional Requirements)
1. **Giao diện (UI/UX):** Thiết kế lại hiện đại, chuyên nghiệp (bảng màu Dark/Light tinh gọn, dùng bộ icon SVG đồng nhất thay thế icon emoji thô, typography rõ ràng cho cả UI và code monospace, khoảng trắng và độ tương phản đạt chuẩn đọc lâu không mỏi mắt).
2. **Kiến trúc mã nguồn:** Tách module rõ ràng ở cả Backend (theo nhóm API/Blueprint) và Frontend (tách CSS tokens/components, tách JS theo module chức năng hoặc component rõ ràng), dễ đọc và kiểm thử.
3. **Chất lượng & Kiểm thử:** Không còn lỗi lint nghiêm trọng (`ruff`), không còn lỗi cú pháp JS, tất cả endpoint và luồng nghiệp vụ quan trọng đều có unit test tự động (`pytest`) đạt 100% pass.

---

## 4. Quyết định Kỹ thuật Đã Chốt (GATE 2)
1. **Giao diện & Icon:** Phong cách **Pro Developer Dark-first** (hỗ trợ chuyển đổi **Dark / Light Mode**), sử dụng bộ icon **Lucide SVG** nhúng cục bộ (hoạt động offline), thay thế icon emoji thô.
2. **Kiến trúc Frontend:** **Zero-Build** (Flask + Jinja2 + Vue 3 ES Modules thuần trình duyệt), chạy trực tiếp qua `GSM.bat` không cần Node.js/Vite.
3. **Ngưỡng Diff lớn:** Cảnh báo và cho phép bấm **"Vẫn hiển thị toàn bộ"** khi diff > `2.000` dòng hoặc file nhị phân/minified.
4. **Tương thích API ZIP:** Giữ cả `/api/projects/<id>/archive-zip` và `/api/git/archive-zip` dùng `git archive` (loại trừ `.git/`).
5. **Cấu trúc Backend:** Tách `app.py` thành các Flask Blueprints trong `gsm/routes/`, vẫn giữ các symbol tương thích trên `app` cho test suite hiện có.
6. **Xử lý Offline/Timeout:** Đặt timeout ngắn (`3–5s`) cho các API thăm dò GitHub/Gitea trên Dashboard; khi mất mạng hiển thị badge `Offline` + nút thử lại, không chặn thao tác Git cục bộ.

