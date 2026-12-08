---
name: verify
description: Kịch bản kiểm chứng baseline và nghiệm thu cuối cho Git Smart Manager (GSM).
---

# GSM Verification Skill

Chạy đầy đủ các cổng kiểm chứng sau mọi thay đổi:

1. **Harness Gate:**
   ```bash
   "C:\Program Files\Git\bin\bash.exe" .agent/scripts/verify-harness.sh
   ```
2. **Tiêu chí Đạt (Pass Criteria):**
   - Không có suppression comments (`# noqa`, `# type: ignore`, `@ts-ignore`, `HACK:`, `WORKAROUND:`).
   - `ruff check --select F,E9 app.py gsm tests release_ota.py` trả về `0` lỗi.
   - `node --check` trên tất cả `static/js/*.js` trả về exit `0`.
   - `pytest -q` đạt **44/44 passed** (100%).
