#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$ROOT_DIR"

echo "=== [1/4] Suppression & Workaround Gate (git diff + core files) ==="
PATTERN='(#\s*(noqa|type:\s*ignore|pylint:\s*disable)|@ts-ignore|@ts-nocheck|@ts-expect-error|eslint-disable|//\s*nolint|#\[allow\(|HACK:|WORKAROUND:)'

# Scan staged/unstaged diff added lines
DIFF_HITS=$(git diff -U0 -- app.py gsm static/js tests release_ota.py 2>/dev/null | grep -E '^\+[^+]' | grep -E "$PATTERN" || true)
if [[ -n "$DIFF_HITS" ]]; then
  echo "[FAIL] Phát hiện suppression comment hoặc HACK/WORKAROUND trong git diff:"
  echo "$DIFF_HITS"
  exit 1
fi

# Scan core Python & JS source files
SRC_HITS=$(grep -rnE "$PATTERN" app.py gsm static/js release_ota.py 2>/dev/null || true)
if [[ -n "$SRC_HITS" ]]; then
  echo "[FAIL] Phát hiện suppression comment hoặc HACK/WORKAROUND trong mã nguồn:"
  echo "$SRC_HITS"
  exit 1
fi
echo "[PASS] Không có suppression comment hay HACK/WORKAROUND."

echo "=== [2/4] Python Lint (ruff F, E9) ==="
RUFF_BIN=""
if command -v ruff >/dev/null 2>&1; then
  RUFF_BIN="ruff"
elif [[ -x "/c/Users/phamn/AppData/Local/hermes/hermes-agent/venv/Scripts/ruff.exe" ]]; then
  RUFF_BIN="/c/Users/phamn/AppData/Local/hermes/hermes-agent/venv/Scripts/ruff.exe"
fi

if [[ -n "$RUFF_BIN" ]]; then
  "$RUFF_BIN" check --select F,E9 app.py gsm tests release_ota.py
else
  echo "[WARN] Không tìm thấy ruff, bỏ qua bước ruff."
fi

echo "=== [3/4] JavaScript Syntax Check (node --check) ==="
if command -v node >/dev/null 2>&1; then
  for jsf in static/js/*.js; do
    node --check "$jsf"
  done
  echo "[PASS] Toàn bộ file JS hợp lệ."
else
  echo "[WARN] Không tìm thấy node, bỏ qua bước node --check."
fi

echo "=== [4/4] Pytest Suite ==="
PY_BIN=""
if [[ -x "/c/Users/phamn/scoop/apps/python313/current/python.exe" ]]; then
  PY_BIN="/c/Users/phamn/scoop/apps/python313/current/python.exe"
elif command -v python >/dev/null 2>&1; then
  PY_BIN="python"
fi

if [[ -z "$PY_BIN" ]]; then
  echo "[FAIL] Không tìm thấy Python để chạy pytest."
  exit 1
fi

"$PY_BIN" -m pytest -q
echo "=== [ALL HARNESS GATES PASSED] ==="
