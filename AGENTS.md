# Git Smart Manager (GSM) — Agent Engineering Guide

## Tổng quan Kiến trúc
- **Backend:** Python 3.13 + Flask (`app.py` là entry point, các route chia thành 5 Blueprints trong `gsm/routes/`: `projects`, `git_ops`, `ota`, `settings`, `dialogs`).
- **Core Services:** `gsm/config.py`, `gsm/storage.py`, `gsm/git_utils.py`, `gsm/api_utils.py`, `gsm/ota_utils.py`.
- **Frontend (Zero-Build):** Jinja2 (`templates/` + `templates/partials/`) + CSS Design Tokens (`static/css/`) + Vue 3 ES Modules (`static/js/`).
- **Tests:** `tests/` (chạy qua `pytest` với `pytest.ini`).

## Quy tắc Bắt buộc (Harness Engineering)
1. Đọc `.agent/rules/harness-engineering.md` trước mọi thay đổi mã nguồn.
2. **Thiết kế ranh giới trước khi code:** Mọi endpoint mới phải nằm đúng Blueprint trong `gsm/routes/`; mọi thao tác file phải có Path Traversal Guard (`Path.resolve().relative_to()`).
3. **Subtract Before You Add:** Xóa code thừa, import trùng, và legacy helpers ngay khi thay thế — không giữ shim.
4. **Cấm tuyệt đối suppression comments:** Không dùng `# noqa`, `# type: ignore`, `# pylint: disable`, `@ts-ignore`, `@ts-nocheck`, `eslint-disable`, `HACK:`, `WORKAROUND:`.
5. **Cổng nghiệm thu bắt buộc:** Trước khi báo hoàn thành, luôn chạy:
   `C:\Program Files\Git\bin\bash.exe .agent/scripts/verify-harness.sh`
