#!/usr/bin/env python3
"""Zero-dependency repository hygiene & pre-commit secret scanner (Python 3.10+ stdlib).

Scans repository files or git staged files for:
- High-entropy API tokens, private key headers, SQLCipher pragma keys, hardcoded assignments
- Machine-specific Windows user paths, DESKTOP-* hostnames, private overlay IPs/domains
- Dangerous filenames (.env, private keys, cookies, databases, binaries, local blocklist)
- Oversized files (default > 5.0 MiB, configurable via --max-mb)
- User-defined local-only rules loaded from .hygiene-local-blocklist.txt

Security invariant: matched secret or PII values are NEVER echoed to stdout or stderr.
"""
from __future__ import annotations

import argparse
import fnmatch
import re
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

DEFAULT_MAX_MB = 5.0
LOCAL_BLOCKLIST_FILENAME = ".hygiene-local-blocklist.txt"

SKIP_DIR_NAMES = frozenset({
    ".git",
    "node_modules",
    ".venv",
    "venv",
    "__pycache__",
    ".pytest_cache",
    ".mypy_cache",
    ".ruff_cache",
})

FORBIDDEN_NAME_GLOBS = (
    "*cookie*",
    ".secrets",
    "id_ed25519*",
    "id_rsa*",
    "*.pem",
    "*.pfx",
    "*.p12",
    "*.key",
    "*.db",
    "*.db-wal",
    "*.db-shm",
    "*.db-journal",
    # Keep the existing rule names for database files in scanner output.
    "*.sqlite",
    "*.sqlite3",
    "*.sqlite*",
    "*.exe",
    "*.dll",
)

ALLOWED_ENV_NAMES = frozenset({".env.example", ".env.sample", ".env.template"})

PLACEHOLDER_VALUES = frozenset({
    "fake-test-key",
    "your-api-key",
    "your_api_key",
    "your-token",
    "your_token",
    "your-secret",
    "your_secret",
    "changeme",
    "change-me",
    "change_me",
    "replace-me",
    "replace_me",
    "placeholder",
    "example",
    "dummy",
    "redacted",
    "todo",
    "xxxx",
    "xxxxxxxx",
})

TEXT_EXTENSIONS = frozenset({
    ".py", ".pyw", ".js", ".mjs", ".cjs", ".ts", ".tsx", ".jsx",
    ".html", ".htm", ".css", ".scss", ".json", ".jsonl", ".md", ".txt",
    ".ps1", ".psm1", ".sh", ".bash", ".zsh", ".bat", ".cmd",
    ".yml", ".yaml", ".toml", ".ini", ".cfg", ".conf", ".env",
    ".example", ".sample", ".template", ".svg", ".xml", ".csv", ".tsv",
    ".sql", ".go", ".rs", ".java", ".kt", ".rb", ".php",
    ".c", ".h", ".cpp", ".hpp", ".cs", ".swift", ".tf", ".tfvars",
})

EXTRA_TEXT_NAMES = frozenset({
    "dockerfile",
    "makefile",
    ".gitignore",
    ".gitattributes",
    ".dockerignore",
    "license",
    "procfile",
    "pre-commit",
})

HARDCODED_ASSIGN_RX = re.compile(
    r"""(?i)\b(?:api[_-]?key|password|passwd|secret[_-]?key|enc[_-]?key|access[_-]?token|auth[_-]?token|passphrase_hex)\s*[:=]\s*["']([^"'\r\n]{4,})["']"""
)

BUILTIN_RULES: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("token_github_classic", re.compile(r"\bghp_[A-Za-z0-9]{20,}\b")),
    ("token_github_oauth", re.compile(r"\bgho_[A-Za-z0-9]{20,}\b")),
    ("token_github_pat", re.compile(r"\bgithub_pat_[A-Za-z0-9_]{20,}\b")),
    ("token_huggingface", re.compile(r"\bhf_[A-Za-z0-9]{20,}\b")),
    ("token_openai_like", re.compile(r"\bsk-(?:proj-[A-Za-z0-9_-]{20,}|[A-Za-z0-9]{16,})\b")),
    ("token_anthropic", re.compile(r"\bsk-ant-[A-Za-z0-9_-]{20,}\b")),
    ("token_aws_access_key", re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b")),
    ("private_key_header", re.compile(r"BEGIN [A-Z ]+ PRIVATE KEY")),
    ("sqlcipher_pragma_key", re.compile(r"(?i)\bpragma\s+key\s*=")),
    ("win_user_path", re.compile(r"(?i)[A-Za-z]:\x5cUsers\x5c[^\x5c\s\"'`]+")),
    ("local_hostname", re.compile(r"DESKTOP-[A-Z0-9]+")),
    (
        "private_tailscale_or_cgnat",
        re.compile(
            r"(?i)(?:\b100\.(?:6[4-9]|[7-9]\d|1[01]\d|12[0-7])\.\d{1,3}\.\d{1,3}\b|[a-z0-9.-]+\.ts\.net\b)"
        ),
    ),
)


@dataclass(frozen=True)
class Finding:
    """Single hygiene violation without any matched secret text."""

    rel_path: str
    lineno: int
    rule: str

    def format(self) -> str:
        return f"{self.rel_path}:{self.lineno}: {self.rule}"


@dataclass(frozen=True)
class BlocklistRule:
    """Compiled rule loaded from a local-only blocklist file."""

    name: str
    pattern: re.Pattern[str]


def is_placeholder(value: str) -> bool:
    v = value.strip().lower()
    if v in PLACEHOLDER_VALUES:
        return True
    if v.startswith("<") and v.endswith(">"):
        return True
    if v.startswith("${") or v.startswith("__"):
        return True
    if any(marker in v for marker in ("fake", "dummy", "example", "placeholder", "redacted")):
        return True
    return False


def check_filename(rel_path: Path, *, forbid_local_blocklist: bool = True) -> str | None:
    name = rel_path.name.lower()
    if forbid_local_blocklist and name == LOCAL_BLOCKLIST_FILENAME:
        return "forbidden_local_blocklist"
    if (name == ".env" or name.startswith(".env.")) and name not in ALLOWED_ENV_NAMES:
        return "forbidden_env_file"
    for pattern in FORBIDDEN_NAME_GLOBS:
        if fnmatch.fnmatch(name, pattern):
            return f"forbidden_filename({pattern})"
    return None


def load_blocklist(path: Path) -> list[BlocklistRule]:
    """Load plain-text keywords and regex:/iregex: lines from a local blocklist file."""
    try:
        raw_text = path.read_text(encoding="utf-8-sig")
    except OSError as exc:
        raise RuntimeError(f"failed to read blocklist file ({path.name}): {exc}") from exc

    rules: list[BlocklistRule] = []
    for lineno, raw_line in enumerate(raw_text.splitlines(), start=1):
        stripped = raw_line.strip()
        if not stripped or stripped.startswith("#"):
            continue

        rule_name = f"local_blocklist(line_{lineno})"
        if stripped.startswith("regex:"):
            expr = stripped[len("regex:"):].strip()
            if not expr:
                continue
            try:
                compiled = re.compile(expr)
            except re.error as exc:
                raise ValueError(f"invalid regex in blocklist line {lineno}: {exc.msg}") from None
            rules.append(BlocklistRule(name=rule_name, pattern=compiled))
        elif stripped.startswith("iregex:"):
            expr = stripped[len("iregex:"):].strip()
            if not expr:
                continue
            try:
                compiled = re.compile(expr, re.IGNORECASE)
            except re.error as exc:
                raise ValueError(f"invalid iregex in blocklist line {lineno}: {exc.msg}") from None
            rules.append(BlocklistRule(name=rule_name, pattern=compiled))
        else:
            compiled = re.compile(re.escape(stripped), re.IGNORECASE)
            rules.append(BlocklistRule(name=rule_name, pattern=compiled))
    return rules


def is_git_tracked(root: Path, file_path: Path) -> bool:
    """Return True if file_path is tracked in the git index under root."""
    if not (root / ".git").exists():
        return False
    try:
        rel = file_path.resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        return False
    proc = subprocess.run(
        ["git", "-C", str(root), "ls-files", "--error-unmatch", "--", rel],
        capture_output=True,
        check=False,
    )
    return proc.returncode == 0


def iter_repo_files(root: Path, *, excluded_resolved: set[Path] | None = None) -> list[Path]:
    excluded = excluded_resolved or set()
    result: list[Path] = []
    for p in root.rglob("*"):
        if not p.is_file():
            continue
        rel_parts = p.relative_to(root).parts
        if any(part in SKIP_DIR_NAMES for part in rel_parts):
            continue
        if excluded and p.resolve() in excluded:
            continue
        result.append(p)
    return sorted(result)


def iter_staged_files(root: Path) -> list[Path]:
    proc = subprocess.run(
        [
            "git",
            "-c",
            "core.quotepath=false",
            "-C",
            str(root),
            "diff",
            "--cached",
            "--name-only",
            "--diff-filter=ACM",
            "-z",
        ],
        capture_output=True,
        check=False,
    )
    if proc.returncode != 0:
        raise RuntimeError(f"git diff --cached failed with exit code {proc.returncode}")
    files: list[Path] = []
    for raw in proc.stdout.split(b"\x00"):
        if not raw:
            continue
        rel = raw.decode("utf-8", errors="replace")
        p = root / rel
        if p.is_file():
            files.append(p)
    return sorted(files)


def scan_files(
    root: Path,
    files: list[Path],
    *,
    max_bytes: int,
    extra_rules: list[BlocklistRule] | None = None,
) -> list[Finding]:
    findings: list[Finding] = []
    blocklist_rules = extra_rules or []

    for p in files:
        rel = p.relative_to(root)
        rel_str = rel.as_posix()

        fname_issue = check_filename(rel, forbid_local_blocklist=True)
        if fname_issue:
            findings.append(Finding(rel_str, 0, fname_issue))
            continue

        try:
            size = p.stat().st_size
        except OSError as exc:
            findings.append(Finding(rel_str, 0, f"stat_error({type(exc).__name__})"))
            continue

        if size > max_bytes:
            findings.append(Finding(rel_str, 0, f"file_too_large({size}_bytes_gt_{max_bytes})"))
            continue

        ext = p.suffix.lower()
        name_lower = p.name.lower()
        if ext not in TEXT_EXTENSIONS and name_lower not in EXTRA_TEXT_NAMES:
            continue

        try:
            text = p.read_text(encoding="utf-8-sig", errors="replace")
        except OSError as exc:
            findings.append(Finding(rel_str, 0, f"read_error({type(exc).__name__})"))
            continue

        for lineno, line in enumerate(text.splitlines(), start=1):
            for rule_name, pattern in BUILTIN_RULES:
                if pattern.search(line):
                    findings.append(Finding(rel_str, lineno, rule_name))
            for rule in blocklist_rules:
                if rule.pattern.search(line):
                    findings.append(Finding(rel_str, lineno, rule.name))
            for match in HARDCODED_ASSIGN_RX.finditer(line):
                if not is_placeholder(match.group(1)):
                    findings.append(Finding(rel_str, lineno, "hardcoded_secret_assignment"))

    return findings


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Zero-dependency repository hygiene & pre-commit secret scanner"
    )
    parser.add_argument(
        "--root",
        type=Path,
        default=Path.cwd(),
        help="Repository root directory (default: current working directory)",
    )
    parser.add_argument(
        "--staged",
        action="store_true",
        help="Scan only git staged files (for pre-commit hooks)",
    )
    parser.add_argument(
        "--max-mb",
        type=float,
        default=DEFAULT_MAX_MB,
        help=f"Maximum allowed file size in MiB (default: {DEFAULT_MAX_MB})",
    )
    parser.add_argument(
        "--blocklist",
        type=Path,
        default=None,
        help=(
            f"Optional path to a local blocklist file. When omitted, automatically loads "
            f"<root>/{LOCAL_BLOCKLIST_FILENAME} if present."
        ),
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    root = args.root.resolve()
    if not root.is_dir():
        print(f"[repo_hygiene] ERROR: root directory not found: {root}", file=sys.stderr)
        return 2

    if args.max_mb <= 0:
        print("[repo_hygiene] ERROR: --max-mb must be greater than 0", file=sys.stderr)
        return 2
    max_bytes = int(args.max_mb * 1024 * 1024)

    blocklist_path: Path | None = None
    if args.blocklist is not None:
        candidate = args.blocklist if args.blocklist.is_absolute() else (Path.cwd() / args.blocklist)
        blocklist_path = candidate.resolve()
        if not blocklist_path.is_file():
            print(f"[repo_hygiene] ERROR: blocklist file not found: {blocklist_path}", file=sys.stderr)
            return 2
    else:
        default_bl = root / LOCAL_BLOCKLIST_FILENAME
        if default_bl.is_file():
            blocklist_path = default_bl.resolve()

    extra_rules: list[BlocklistRule] = []
    if blocklist_path is not None:
        try:
            extra_rules = load_blocklist(blocklist_path)
        except (RuntimeError, ValueError) as exc:
            print(f"[repo_hygiene] ERROR: {exc}", file=sys.stderr)
            return 2

    try:
        if args.staged:
            files = iter_staged_files(root)
        else:
            excluded: set[Path] = set()
            if blocklist_path is not None and not is_git_tracked(root, blocklist_path):
                excluded.add(blocklist_path)
            files = iter_repo_files(root, excluded_resolved=excluded)
    except RuntimeError as exc:
        print(f"[repo_hygiene] ERROR: {exc}", file=sys.stderr)
        return 2

    findings = scan_files(root, files, max_bytes=max_bytes, extra_rules=extra_rules)
    if findings:
        print(f"[repo_hygiene] FAILED ({len(findings)} issue(s)) in {root}:", file=sys.stderr)
        for item in findings:
            print(f"  - {item.format()}", file=sys.stderr)
        return 1

    rule_note = f", {len(extra_rules)} local rule(s)" if extra_rules else ""
    print(f"[repo_hygiene] OK ({len(files)} file(s) scanned{rule_note}, 0 issues) in {root}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
