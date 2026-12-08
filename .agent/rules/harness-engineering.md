---
trigger: always_on
---

# Harness Engineering Rules (Git Smart Manager)

1. **Tư duy Poteto-Mode & Architect:**
   - Giữ ranh giới module rõ ràng: `gsm/routes/*` chỉ xử lý HTTP/JSON validation và gọi xuống `gsm/*_utils.py` / `gsm/storage.py`.
   - Không viết logic Git CLI hoặc HTTP API trực tiếp trong `app.py` hay trong template.
   - Frontend JS giữ Zero-Build ES Modules (`static/js/*.js`), không trùng lặp helper (`api`, `gitCmd`, `toast` chỉ định nghĩa tại `static/js/api.js`).

2. **Kỷ luật Xóa Code Cũ (Subtract Before You Add):**
   - Khi chuyển sang helper mới, migrate toàn bộ caller rồi xóa ngay hàm/code cũ.

3. **Không Khoan Nhượng với Suppression & Workaround:**
   - Cấm tuyệt đối `# noqa`, `# type: ignore`, `# pylint: disable`, `@ts-ignore`, `@ts-nocheck`, `eslint-disable`, `HACK:`, `WORKAROUND:`.
   - Với symbol re-export cho test patching trong `app.py`, dùng `__all__` chuẩn PEP 8 thay vì `# noqa: F401`.

4. **Bằng chứng Thực tế (Verification Gate):**
   - Mọi thay đổi phải vượt qua `.agent/scripts/verify-harness.sh` (`ruff`, `node --check`, `pytest`) với 0 lỗi trước khi kết thúc.
