# vibe-ship-kit

English | [简体中文](./README.md)

![Visibility: Public](https://img.shields.io/badge/Visibility-Public-1f6feb)
![Python: 3.10+](https://img.shields.io/badge/Python-3.10%2B-3776ab)
![Dependencies: Zero Stdlib Only](https://img.shields.io/badge/Dependencies-Zero%20Stdlib%20Only-0078d4)
![Tests: 18 Passed](https://img.shields.io/badge/Tests-18%20Passed-2ea043)
![License: MIT](https://img.shields.io/badge/License-MIT-8957e5)

> **What it is**: A **zero-dependency clean-room GitHub shipping kit** for solo developers and vibe coders. Clone it once and add a stdlib static secret/PII/size scanner, cross-platform `pre-commit` dual guardrails, local-only personal blocklist isolation, and bilingual project templates to any repository in five minutes.
>
> **Why it exists (four-gate export checkpoint)**: Fast AI-assisted coding makes it easy to sweep a temporary token, a machine path, a SQLite cache, or a personal handle into `git add .`. `vibe-ship-kit` models shipping to GitHub like a four-gate export checkpoint. Gate 1 checks filenames, file size, and generic secret signatures (`repo_hygiene.py`). Gate 2 applies your private local-only watchlist (`.hygiene-local-blocklist.txt`, never committed). Gate 3 runs high-entropy secret scanning (`gitleaks`) on staged diffs and commit history. Gate 4 verifies your tests pass in a blank temporary directory with zero hidden host dependencies.

---

## Table of Contents

- [1. Core Capabilities](#1-core-capabilities)
- [2. Architecture and Design Rationale](#2-architecture-and-design-rationale)
- [3. Five-Minute Quick Start](#3-five-minute-quick-start)
- [4. CLI Reference and Environment Variables](#4-cli-reference-and-environment-variables)
- [5. Repository Map and Ignore Boundaries](#5-repository-map-and-ignore-boundaries)
- [6. Command Cookbook](#6-command-cookbook)
- [7. Contributing and Known Boundaries](#7-contributing-and-known-boundaries)
- [8. Companion Docs and License](#8-companion-docs-and-license)

---

## 1. Core Capabilities

| Area | Problem Solved | Key Files |
| :--- | :--- | :--- |
| **Zero-dependency hygiene scanner** | Runs on Python 3.10+ stdlib alone to catch API tokens, private key headers, SQLCipher pragma keys, hardcoded assignments, Windows user paths, hostnames, private overlay networks, dangerous filenames, and oversized files without ever echoing matched secrets. | `scripts/repo_hygiene.py`, `scripts/check_hygiene.py` |
| **Local blocklist isolation** | Keeps personal usernames, legacy handles, client codenames, and custom regexes in a git-ignored `.hygiene-local-blocklist.txt` so public repos never carry personal identifiers. | `templates/.hygiene-local-blocklist.example.txt` |
| **Cross-platform `pre-commit` guard** | Installs an LF-normalized POSIX `pre-commit` hook via PowerShell 5.1/7+ or POSIX `sh`, chaining `repo_hygiene.py --staged` and `gitleaks protect --staged --no-banner --redact`. | `scripts/install-hook.ps1`, `scripts/install-hook.sh` |
| **Ready-to-ship repo templates** | Ships generalized Chinese documentation guidelines, `.gitignore`, PR checklist, GitHub Actions example, MIT license template, and placeholder-only `.env.example`. | `templates/*`, `.github/ci.yml.example` |
| **Behavior-driven stdlib tests** | Uses Python `unittest` with dynamically assembled synthetic fixtures to verify every rule, zero secret echoing, `--staged` mode, installer safety, and live `git commit` blocking. | `tests/test_vibe_ship_kit.py` |

---

## 2. Architecture and Design Rationale

### Four-Gate Interception Flow

```mermaid
flowchart TD
    DEV["Local Workspace<br/>(Code / Docs / Synthetic Fixtures)"] --> STAGE["git add Staged Files"]
    BL[".hygiene-local-blocklist.txt<br/>(Local Private Rules, git-ignored)"] -. "Read-only load, staging forbidden" .-> G1
    STAGE --> G1["Gate 1: repo_hygiene.py --staged<br/>(Filenames / Size / Built-in Rules / Local Blocklist)"]
    G1 -- "Rule triggered" --> BLOCK1["Fail-Closed Commit Block<br/>Prints path:line:rule only (Zero Echo)"]
    G1 -- "0 issues" --> G2["Gate 2: gitleaks protect --staged --redact<br/>(Entropy & Provider Fingerprints)"]
    G2 -- "Leak detected" --> BLOCK2["Commit Blocked with Redacted Report"]
    G2 -- "no leaks found" --> COMMIT["Local Git Commit Created"]
    COMMIT --> G3["Gate 3: Full-Tree & History Audit<br/>repo_hygiene.py --root . + gitleaks detect"]
    G3 --> G4["Gate 4: Clean-Room Blind Reproduction<br/>python -m unittest discover -s tests -v"]
    G4 -- "All green" --> PUSH["Safe Push to GitHub"]
```

### Why Clean-Room Whitelist Export Beats Rewriting Dirty History with `git filter-repo`

When an older working directory already holds `.env` files, personal paths, or local databases, scrubbing history in place with `git filter-repo` and force-pushing carries four persistent risks:

1. **Dangling objects and remote caches**: Pull request refs, forks, and prior clones can keep old commit SHAs reachable even after a history rewrite.
2. **Silent residue**: Scratch logs, binary caches, and accidental exports spread across dozens of commits are easy to miss when scrubbing by denylist.
3. **High blast radius**: Rewriting history invalidates every existing branch and working tree.
4. **Inverting the safety model**: History scrubbing is a denylist strategy (hoping you removed every bad byte). Clean-room export is a fail-closed whitelist strategy: keep the original working directory read-only, copy only audited source files, docs, and synthetic test fixtures into a fresh folder, run all four gates, and initialize a clean `main` branch.

### Local Isolation via `.hygiene-local-blocklist.txt`

Hardcoding personal usernames, legacy accounts, or private org names inside a shared scanner turns the scanner itself into a privacy leak. `vibe-ship-kit` separates rules into two layers:

- **Shared built-in layer (`BUILTIN_RULES`)**: Universal token prefixes, private key headers, machine path patterns, overlay network ranges, dangerous filenames, and size caps.
- **Local private layer (`.hygiene-local-blocklist.txt`)**: Stored only on your machine and listed in `.gitignore`. The scanner enforces three invariants:
  1. **Three line formats**: plain text (case-insensitive literal substring match), `regex:<pattern>` (compiled as written), and `iregex:<pattern>` (case-insensitive regex). Blank lines and `#` comments are ignored.
  2. **Zero echo**: Violations print `relative/path:line: local_blocklist(line_N)` to `stderr`. Neither the matched line nor the blocklist keyword is ever printed.
  3. **Self-staging protection**: Staging `.hygiene-local-blocklist.txt` (even via `git add -f`) fails `--staged` with `forbidden_local_blocklist`. A tracked blocklist also fails `--root`, while an untracked git-ignored blocklist is loaded cleanly without flagging itself.

### Built-In Rule Summary

| Category | Checked Patterns | Notes |
| :--- | :--- | :--- |
| **High-entropy tokens** | `ghp_...`, `gho_...`, `github_pat_...`, `hf_...`, `sk-...`, `sk-proj-...`, `sk-ant-...`, `AKIA...` / `ASIA...` | Reports rule ID only, never the value |
| **Private keys & SQLCipher** | `BEGIN <TYPE> PRIVATE KEY`, SQLCipher `PRAGMA key` assignments | Covers RSA, EC, and OpenSSH headers |
| **Hardcoded assignments** | Non-placeholder string values assigned to `api_key`, `password`, `passwd`, `secret_key`, `enc_key`, `access_token`, `auth_token`, `passphrase_hex` | Allows `your-api-key`, `<...>`, `${...}`, `placeholder`, `fake-test-key`, `example`, `dummy`, `redacted` |
| **Machine paths & private overlays** | Windows user paths (`<DRIVE>:\Users\<name>`), `DESKTOP-*` hostnames, RFC 6598 CGNAT (`100.64.x.x/10`), `*.ts.net` domains | Prevents leaking hostnames and tailnet topology |
| **Dangerous filenames** | `.env` and `.env.*` (allowing `.env.example`, `.env.sample`, `.env.template`), `.hygiene-local-blocklist.txt`, `*cookie*`, `.secrets`, `id_rsa*`, `id_ed25519*`, `*.key`, `*.pem`, `*.pfx`, `*.p12`, `*.db`, `*.db-wal`, `*.db-shm`, `*.db-journal`, `*.sqlite*`, `*.exe`, `*.dll` | Rejected by name before reading content |
| **File size limit** | Default `> 5.0 MiB` (`--max-mb` configurable) | Keeps binaries, videos, and weights out of Git |

---

## 3. Five-Minute Quick Start

> **Requirements**: Python 3.10+ and Git. Installing [gitleaks](https://github.com/gitleaks/gitleaks) is recommended for dual-gate staging protection (optional by default unless `VIBE_SHIP_KIT_REQUIRE_GITLEAKS=1`).

### 1. Clone and Run Self-Checks

```bash
git clone https://github.com/Helilyiaan3126/vibe-ship-kit.git
cd vibe-ship-kit
python -m unittest discover -s tests -v
python scripts/check_hygiene.py --root .
```

### 2. Wire Into Any New or Existing Repository

#### Option A: Copy the Scanner Into Your Project (Recommended for Team Repos)

**Windows (PowerShell 5.1 / 7+)**:

```powershell
$TargetRepo = ".\my-project"
New-Item -ItemType Directory -Force -Path "$TargetRepo\scripts", "$TargetRepo\.github" | Out-Null

Copy-Item ".\scripts\repo_hygiene.py" "$TargetRepo\scripts\repo_hygiene.py"
Copy-Item ".\templates\.gitignore.template" "$TargetRepo\.gitignore"
Copy-Item ".\templates\.hygiene-local-blocklist.example.txt" "$TargetRepo\.hygiene-local-blocklist.txt"
Copy-Item ".\templates\PULL_REQUEST_TEMPLATE.md" "$TargetRepo\.github\PULL_REQUEST_TEMPLATE.md"
Copy-Item ".\templates\ci.yml.example" "$TargetRepo\.github\ci.yml.example"

.\scripts\install-hook.ps1 -RepoPath $TargetRepo
python "$TargetRepo\scripts\repo_hygiene.py" --root $TargetRepo
```

**macOS / Linux / Git Bash (POSIX sh)**:

```sh
TARGET_REPO="./my-project"
mkdir -p "$TARGET_REPO/scripts" "$TARGET_REPO/.github"

cp ./scripts/repo_hygiene.py "$TARGET_REPO/scripts/repo_hygiene.py"
cp ./templates/.gitignore.template "$TARGET_REPO/.gitignore"
cp ./templates/.hygiene-local-blocklist.example.txt "$TARGET_REPO/.hygiene-local-blocklist.txt"
cp ./templates/PULL_REQUEST_TEMPLATE.md "$TARGET_REPO/.github/PULL_REQUEST_TEMPLATE.md"
cp ./templates/ci.yml.example "$TARGET_REPO/.github/ci.yml.example"

sh ./scripts/install-hook.sh "$TARGET_REPO"
python3 "$TARGET_REPO/scripts/repo_hygiene.py" --root "$TARGET_REPO"
```

#### Option B: Share One Local Kit Across Multiple Repositories

Set `VIBE_SHIP_KIT_HOME` to your local clone of `vibe-ship-kit`, then run `install-hook.ps1` or `install-hook.sh` against each repository. The installed `pre-commit` hook resolves the scanner in this order:

1. `<REPO_ROOT>/scripts/repo_hygiene.py`
2. `<REPO_ROOT>/scripts/check_hygiene.py`
3. `$VIBE_SHIP_KIT_HOME/scripts/repo_hygiene.py`

---

## 4. CLI Reference and Environment Variables

### `scripts/repo_hygiene.py` Arguments

| Argument | Type / Default | Behavior |
| :--- | :--- | :--- |
| `--root <PATH>` | Path (default: current directory) | Repository root directory to scan. |
| `--staged` | Flag (default: off) | Scan only staged added/copied/modified files (`git diff --cached --diff-filter=ACM`). |
| `--max-mb <FLOAT>` | Float (default: `5.0`) | Maximum allowed file size in MiB. Must be greater than `0`. |
| `--blocklist <PATH>` | Optional path | Explicit local blocklist path. When omitted, auto-loads `<root>/.hygiene-local-blocklist.txt` if present. Fails with exit code `2` if an explicit path does not exist. |

### Exit Codes

| Exit Code | Meaning |
| :--- | :--- |
| `0` | Clean scan (`0 issues`). |
| `1` | One or more hygiene issues found (details written to `stderr` without matched secret values). |
| `2` | Boundary or configuration error (missing root, invalid `--max-mb`, missing explicit `--blocklist`, invalid regex, or `git diff --cached` failure). |

### Hook Environment Variables (see `templates/.env.example`)

| Variable | Default | Purpose |
| :--- | :--- | :--- |
| `VIBE_SHIP_KIT_HOME` | unset | Fallback path to a shared local clone of `vibe-ship-kit` when the target repo has no `scripts/repo_hygiene.py`. |
| `VIBE_SHIP_KIT_REQUIRE_GITLEAKS` | `0` | Set to `1` to fail `pre-commit` when `gitleaks` is missing from `PATH`. |

---

## 5. Repository Map and Ignore Boundaries

```text
vibe-ship-kit/
├── scripts/
│   ├── repo_hygiene.py          # Zero-dependency Python 3.10+ scanner
│   ├── check_hygiene.py         # Synchronized copy used for self-checks
│   ├── install-hook.ps1         # PowerShell 5.1/7+ pre-commit installer
│   └── install-hook.sh          # POSIX sh pre-commit installer (LF endings)
├── templates/
│   ├── .hygiene-local-blocklist.example.txt  # Local blocklist template
│   ├── STYLE_GUIDE_CN.md        # Generalized Chinese repo documentation guide
│   ├── .gitignore.template      # Secret-safe .gitignore template
│   ├── PULL_REQUEST_TEMPLATE.md # PR self-check template
│   ├── ci.yml.example           # GitHub Actions CI template
│   ├── LICENSE.MIT              # Generic MIT license template
│   └── .env.example             # Placeholder-only env template
├── tests/
│   └── test_vibe_ship_kit.py    # 18 stdlib unittest cases (including live git commit hook tests)
├── .github/
│   ├── PULL_REQUEST_TEMPLATE.md # Repository PR template
│   └── ci.yml.example           # Example CI workflow (kept outside .github/workflows/)
├── AGENTS.md                    # AI coding agent contract
├── CONTRIBUTING.md              # Contribution and CI activation guide
├── CHANGELOG.md                 # Release history
├── README.md                    # Simplified Chinese primary README
├── README_EN.md                 # Full English README
├── LICENSE                      # MIT License © 2026 HeLilyian3126
├── .gitignore                   # Ignore boundaries
└── .gitattributes               # Cross-platform line-ending policy
```

**Never tracked in Git**: `.hygiene-local-blocklist.txt`, `.env` / `.env.*` (except templates), `.secrets`, `*cookie*`, `id_rsa*`, `id_ed25519*`, `*.key`, `*.pem`, `*.pfx`, `*.p12`, `*.db`, `*.db-wal`, `*.db-shm`, `*.db-journal`, `*.sqlite*`, `*.exe`, `*.dll`.

---

## 6. Command Cookbook

```bash
# Scan the full repository (auto-loads .hygiene-local-blocklist.txt if present)
python scripts/repo_hygiene.py --root .

# Scan only git staged files
python scripts/repo_hygiene.py --root . --staged

# Enforce a tighter 2 MiB file cap with an external blocklist
python scripts/repo_hygiene.py --root . --max-mb 2.0 --blocklist ../shared-blocklist.txt

# Back up an existing custom pre-commit hook and install vibe-ship-kit
# PowerShell:
.\scripts\install-hook.ps1 -RepoPath . -Force
# POSIX sh:
sh scripts/install-hook.sh . --force

# Run Gitleaks on both working tree and commit history before pushing
gitleaks detect --no-git --source . --redact
gitleaks detect --source . --redact
```

---

## 7. Contributing and Known Boundaries

### Mandatory Pre-PR Checks

```bash
python -m unittest discover -s tests -v
python scripts/check_hygiene.py --root .
gitleaks detect --no-git --source . --redact
```

### Known Boundaries

1. **Static scanning does not replace credential rotation**: If a live key was already pushed to a public remote, revoke and rotate it immediately at the provider.
2. **Text allowlist scanning**: Content rules scan known source and config extensions plus extensionless config files (`Dockerfile`, `Makefile`, `.gitignore`, etc.). Binary archives and image EXIF metadata are not parsed; dangerous binaries and oversized files are blocked by filename and `--max-mb`.
3. **Optional local `gitleaks` by default**: To preserve zero-dependency usability, a missing `gitleaks` binary prints a warning instead of failing `pre-commit` unless `VIBE_SHIP_KIT_REQUIRE_GITLEAKS=1` is set.
4. **No active `.github/workflows/` directory by default**: Workflows remain in `.github/ci.yml.example` so tokens without the `workflow` OAuth scope can push cleanly. Copy it to `.github/workflows/ci.yml` when ready to enable GitHub Actions.

---

## 8. Companion Docs and License

| Document | Purpose |
| :--- | :--- |
| [README.md](./README.md) | Simplified Chinese primary documentation |
| [AGENTS.md](./AGENTS.md) | Engineering boundaries and hygiene contract for AI coding agents |
| [CONTRIBUTING.md](./CONTRIBUTING.md) | Branch conventions, hook setup, and GitHub Actions activation |
| [CHANGELOG.md](./CHANGELOG.md) | Version changelog |
| [templates/STYLE_GUIDE_CN.md](./templates/STYLE_GUIDE_CN.md) | Reusable Chinese documentation and shipping standard |

Licensed under the [MIT License](./LICENSE) (Copyright © 2026 HeLilyian3126).
