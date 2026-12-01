#!/bin/sh
# Install the vibe-ship-kit pre-commit hygiene hook into a Git repository (POSIX sh).
# Usage: sh scripts/install-hook.sh [REPO_PATH] [--force]
set -eu

REPO_PATH="."
FORCE=0

for arg in "$@"; do
  case "$arg" in
    --force|-f)
      FORCE=1
      ;;
    -h|--help)
      echo "Usage: sh scripts/install-hook.sh [REPO_PATH] [--force]"
      exit 0
      ;;
    *)
      REPO_PATH="$arg"
      ;;
  esac
done

if [ ! -d "$REPO_PATH" ]; then
  echo "[install-hook] ERROR: repository path not found: $REPO_PATH" >&2
  exit 2
fi

REPO_ABS="$(cd "$REPO_PATH" && pwd)"

if command -v git >/dev/null 2>&1; then
  HOOKS_RAW="$(git -C "$REPO_ABS" rev-parse --git-path hooks 2>/dev/null || true)"
else
  HOOKS_RAW=""
fi

if [ -n "$HOOKS_RAW" ]; then
  case "$HOOKS_RAW" in
    /*|[A-Za-z]:/*)
      HOOKS_DIR="$HOOKS_RAW"
      ;;
    *)
      HOOKS_DIR="$REPO_ABS/$HOOKS_RAW"
      ;;
  esac
else
  HOOKS_DIR="$REPO_ABS/.git/hooks"
fi

if [ ! -d "$HOOKS_DIR" ]; then
  echo "[install-hook] ERROR: Git hooks directory not found: $HOOKS_DIR (run git init first)" >&2
  exit 2
fi

HOOK_PATH="$HOOKS_DIR/pre-commit"
MARKER="# vibe-ship-kit:pre-commit-v1"

if [ -f "$HOOK_PATH" ]; then
  if ! grep -Fq "$MARKER" "$HOOK_PATH"; then
    if [ "$FORCE" -ne 1 ]; then
      echo "[install-hook] ERROR: existing custom pre-commit hook at $HOOK_PATH. Pass --force to back up and replace." >&2
      exit 1
    fi
    cp "$HOOK_PATH" "$HOOK_PATH.bak"
    echo "Backed up existing pre-commit hook to: $HOOK_PATH.bak"
  fi
fi

cat <<'EOF' > "$HOOK_PATH"
#!/bin/sh
# vibe-ship-kit:pre-commit-v1
set -eu

REPO_ROOT="$(git rev-parse --show-toplevel)"

PY_BIN=""
for cand in python python3; do
  if command -v "$cand" >/dev/null 2>&1 && "$cand" -c "import sys" >/dev/null 2>&1; then
    PY_BIN="$cand"
    break
  fi
done

if [ -z "$PY_BIN" ]; then
  echo "[pre-commit] ERROR: Python 3.10+ not found on PATH." >&2
  exit 1
fi

SCANNER=""
if [ -f "$REPO_ROOT/scripts/repo_hygiene.py" ]; then
  SCANNER="$REPO_ROOT/scripts/repo_hygiene.py"
elif [ -f "$REPO_ROOT/scripts/check_hygiene.py" ]; then
  SCANNER="$REPO_ROOT/scripts/check_hygiene.py"
elif [ -n "${VIBE_SHIP_KIT_HOME:-}" ] && [ -f "$VIBE_SHIP_KIT_HOME/scripts/repo_hygiene.py" ]; then
  SCANNER="$VIBE_SHIP_KIT_HOME/scripts/repo_hygiene.py"
fi

if [ -z "$SCANNER" ]; then
  echo "[pre-commit] ERROR: repo_hygiene.py not found in scripts/ or VIBE_SHIP_KIT_HOME." >&2
  exit 1
fi

"$PY_BIN" "$SCANNER" --root "$REPO_ROOT" --staged

if command -v gitleaks >/dev/null 2>&1; then
  gitleaks protect --staged --no-banner --redact
elif [ "${VIBE_SHIP_KIT_REQUIRE_GITLEAKS:-0}" = "1" ]; then
  echo "[pre-commit] ERROR: gitleaks is required (VIBE_SHIP_KIT_REQUIRE_GITLEAKS=1) but not found on PATH." >&2
  exit 1
else
  echo "[pre-commit] WARNING: gitleaks not found on PATH; ran repo_hygiene.py only." >&2
fi
EOF

chmod +x "$HOOK_PATH"
echo "Installed pre-commit hook: $HOOK_PATH"
