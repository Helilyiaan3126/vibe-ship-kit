<#
.SYNOPSIS
  Install the vibe-ship-kit pre-commit hygiene hook into a Git repository (PowerShell 5.1 / 7+).

.PARAMETER RepoPath
  Target Git repository path. Defaults to the current directory.

.PARAMETER Force
  Overwrite an existing non-vibe-ship-kit pre-commit hook (saves a .bak backup first).
#>
param(
  [Parameter(Position = 0)]
  [string]$RepoPath = ".",

  [switch]$Force
)

$ErrorActionPreference = "Stop"

$resolvedRepo = (Resolve-Path -LiteralPath $RepoPath).Path
$gitHooksDir = $null

if (Get-Command git -ErrorAction SilentlyContinue) {
  $gitHooksRaw = & git -C $resolvedRepo rev-parse --git-path hooks 2>$null
  if ($LASTEXITCODE -eq 0 -and -not [string]::IsNullOrWhiteSpace($gitHooksRaw)) {
    $trimmed = $gitHooksRaw.Trim()
    if ([System.IO.Path]::IsPathRooted($trimmed)) {
      $gitHooksDir = $trimmed
    } else {
      $gitHooksDir = Join-Path $resolvedRepo $trimmed
    }
  }
}

if (-not $gitHooksDir) {
  $gitHooksDir = Join-Path $resolvedRepo ".git\hooks"
}

if (-not (Test-Path -LiteralPath $gitHooksDir)) {
  throw "Git hooks directory not found: $gitHooksDir (run git init first)"
}

$hookPath = Join-Path $gitHooksDir "pre-commit"
$marker = "# vibe-ship-kit:pre-commit-v1"

if (Test-Path -LiteralPath $hookPath) {
  $existing = Get-Content -LiteralPath $hookPath -Raw -ErrorAction SilentlyContinue
  if ($existing -and ($existing -notmatch [regex]::Escape($marker))) {
    if (-not $Force) {
      throw "Existing custom pre-commit hook found at $hookPath. Pass -Force to back it up and replace."
    }
    Copy-Item -LiteralPath $hookPath -Destination "$hookPath.bak" -Force
    Write-Output "Backed up existing pre-commit hook to: $hookPath.bak"
  }
}

$hookContent = @'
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
'@

# Always write LF line endings without UTF-8 BOM so Git Bash executes cleanly on Windows.
$utf8NoBom = New-Object System.Text.UTF8Encoding($false)
[System.IO.File]::WriteAllText($hookPath, ($hookContent -replace "`r`n", "`n"), $utf8NoBom)
Write-Output "Installed pre-commit hook: $hookPath"
