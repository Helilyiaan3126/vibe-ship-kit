"""Behavior tests for vibe-ship-kit (stdlib unittest, zero third-party deps).

All synthetic secrets and dirty fixtures are constructed dynamically inside temporary
directories so the test file itself never contains literal secret tokens or PII.
"""
from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
HYGIENE_SCRIPT = REPO_ROOT / "scripts" / "repo_hygiene.py"
CHECK_HYGIENE_SCRIPT = REPO_ROOT / "scripts" / "check_hygiene.py"
INSTALL_PS1 = REPO_ROOT / "scripts" / "install-hook.ps1"
INSTALL_SH = REPO_ROOT / "scripts" / "install-hook.sh"

BS = chr(92)  # backslash without literal Windows path tokens in source


def run_hygiene(
    args: list[str],
    *,
    script: Path = HYGIENE_SCRIPT,
    cwd: Path | None = None,
    env: dict[str, str] | None = None,
) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(script), *args],
        cwd=str(cwd) if cwd else None,
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )


def run_git(
    repo: Path,
    *args: str,
    env: dict[str, str] | None = None,
) -> subprocess.CompletedProcess[str]:
    merged_env = os.environ.copy()
    if env:
        merged_env.update(env)
    return subprocess.run(
        [
            "git",
            "-c",
            "user.name=Test Runner",
            "-c",
            "user.email=test-runner@users.noreply.github.com",
            "-C",
            str(repo),
            *args,
        ],
        env=merged_env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )


def find_powershell() -> str | None:
    for candidate in ("pwsh", "powershell"):
        found = shutil.which(candidate)
        if found:
            return found
    return None


def find_posix_sh() -> str | None:
    if os.name == "nt":
        git_bin = shutil.which("git")
        if git_bin:
            git_dir = Path(git_bin).resolve().parent.parent
            for rel in ("bin/sh.exe", "usr/bin/sh.exe"):
                candidate = git_dir / rel
                if candidate.is_file():
                    return str(candidate)
        return None
    return shutil.which("sh")


class HygieneScannerTests(unittest.TestCase):
    def test_clean_repository_passes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "README.md").write_text("# Demo Project\n\nClean synthetic text.\n", encoding="utf-8")
            (root / "app.py").write_text("def add(a: int, b: int) -> int:\n    return a + b\n", encoding="utf-8")
            (root / ".env.example").write_text('API_KEY="your-api-key"\n', encoding="utf-8")

            proc = run_hygiene(["--root", str(root)])
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertIn("0 issues", proc.stdout)

    def test_builtin_secret_rules_block_without_echoing_value(self) -> None:
        cases: list[tuple[str, str, str]] = [
            ("token_github_classic", "ghp" + "_" + ("Ab12Cd34Ef" * 3), "ghp" + "_" + ("Ab12Cd34Ef" * 3)),
            ("token_github_oauth", "gho" + "_" + ("Xy98Zw76Vu" * 3), "gho" + "_" + ("Xy98Zw76Vu" * 3)),
            ("token_github_pat", "github_pat" + "_" + ("11AA22BB33CC44DD55EE66" + "_ZZ"), "11AA22BB33CC44DD55EE66"),
            ("token_huggingface", "hf" + "_" + ("Pq12Rs34Tu56Vw78Xy90Za"), "Pq12Rs34Tu56Vw78Xy90Za"),
            ("token_openai_like", "sk" + "-" + ("Mn12Op34Qr56St78Uv90"), "Mn12Op34Qr56St78Uv90"),
            ("token_openai_like", "sk" + "-proj-" + ("Ab12Cd34Ef56Gh78Ij90Kl12"), "Ab12Cd34Ef56Gh78Ij90Kl12"),
            ("token_anthropic", "sk" + "-ant-" + ("Api03_Zz11Yy22Xx33Ww44Vv55"), "Zz11Yy22Xx33Ww44Vv55"),
            ("token_aws_access_key", "AKIA" + "9876543210ABCDEF", "9876543210ABCDEF"),
            ("private_key_header", "-----" + "BEGIN RSA " + "PRIVATE KEY-----", "BEGIN RSA"),
            ("sqlcipher_pragma_key", "PRAGMA " + "key " + "= 'supersecretphrase';", "supersecretphrase"),
        ]

        for expected_rule, line_payload, secret_fragment in cases:
            with self.subTest(rule=expected_rule, fragment=secret_fragment[:8]):
                with tempfile.TemporaryDirectory() as tmp:
                    root = Path(tmp)
                    (root / "leak.py").write_text(f"VAL = {line_payload!r}\n", encoding="utf-8")

                    proc = run_hygiene(["--root", str(root)])
                    self.assertEqual(proc.returncode, 1, f"Expected failure for {expected_rule}")
                    self.assertIn(f"leak.py:1: {expected_rule}", proc.stderr)
                    combined = proc.stdout + "\n" + proc.stderr
                    self.assertNotIn(secret_fragment, combined)

    def test_hardcoded_assignment_vs_placeholders(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            safe_lines = [
                'API_KEY = "your-api-key"',
                'SECRET_KEY = "<your-secret>"',
                'PASSWORD = "${APP_PASSWORD}"',
                'ACCESS_TOKEN = "fake-test-key"',
                'AUTH_TOKEN = "placeholder"',
            ]
            (root / "safe.py").write_text("\n".join(safe_lines) + "\n", encoding="utf-8")
            proc_safe = run_hygiene(["--root", str(root)])
            self.assertEqual(proc_safe.returncode, 0, proc_safe.stderr)

            assigned_val = "liveProd" + "Value99887766"
            (root / "dirty.py").write_text(
                "api" + "_key = " + f'"{assigned_val}"\n',
                encoding="utf-8",
            )
            proc_dirty = run_hygiene(["--root", str(root)])
            self.assertEqual(proc_dirty.returncode, 1)
            self.assertIn("dirty.py:1: hardcoded_secret_assignment", proc_dirty.stderr)
            self.assertNotIn(assigned_val, proc_dirty.stdout + proc_dirty.stderr)

    def test_machine_paths_hostnames_and_private_networks(self) -> None:
        win_user = "alice_synthetic_99"
        win_path = f"C:{BS}Users{BS}{win_user}{BS}Documents{BS}notes.txt"
        hostname = "DESKTOP" + "-9Z8Y7X6"
        cgnat_ip = "100." + "88.42.17"
        ts_domain = "mybox-internal" + ".ts.net"

        cases = [
            ("win_user_path", win_path, win_user),
            ("local_hostname", f"host = '{hostname}'", hostname),
            ("private_tailscale_or_cgnat", f"endpoint = 'http://{cgnat_ip}:8080'", cgnat_ip),
            ("private_tailscale_or_cgnat", f"endpoint = 'https://{ts_domain}'", ts_domain),
        ]

        for expected_rule, content, hidden_fragment in cases:
            with self.subTest(rule=expected_rule, hidden=hidden_fragment):
                with tempfile.TemporaryDirectory() as tmp:
                    root = Path(tmp)
                    (root / "config.toml").write_text(content + "\n", encoding="utf-8")

                    proc = run_hygiene(["--root", str(root)])
                    self.assertEqual(proc.returncode, 1)
                    self.assertIn(f"config.toml:1: {expected_rule}", proc.stderr)
                    self.assertNotIn(hidden_fragment, proc.stdout + proc.stderr)

    def test_forbidden_filenames_and_allowed_env_templates(self) -> None:
        forbidden_names = [
            ".env",
            ".env.local",
            ".env.production",
            "session_cookies.json",
            ".secrets",
            "id_rsa",
            "id_ed25519.pub",
            "server.key",
            "cert.pem",
            "bundle.pfx",
            "bundle.p12",
            "app.db",
            "cache.sqlite",
            "cache.sqlite3",
            "cache.sqlite-wal",
            "cache.sqlite3-shm",
            "cache.sqlite-journal",
            "app.db-wal",
            "app.db-shm",
            "app.db-journal",
            "binary.exe",
            "native.dll",
        ]
        for fname in forbidden_names:
            with self.subTest(filename=fname):
                with tempfile.TemporaryDirectory() as tmp:
                    root = Path(tmp)
                    (root / fname).write_bytes(b"placeholder")
                    proc = run_hygiene(["--root", str(root)])
                    self.assertEqual(proc.returncode, 1, f"{fname} should be blocked")
                    self.assertIn(f"{fname}:0: forbidden_", proc.stderr)

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for allowed in (".env.example", ".env.sample", ".env.template"):
                (root / allowed).write_text('API_KEY="placeholder"\n', encoding="utf-8")
            proc = run_hygiene(["--root", str(root)])
            self.assertEqual(proc.returncode, 0, proc.stderr)

    def test_database_sidecars_ignored_and_force_staged_sidecar_blocked(self) -> None:
        artifacts = [
            "store.db-wal", "store.db-shm", "store.db-journal",
            "store.sqlite3-wal", "store.sqlite-shm", "store.sqlite3-journal",
            "store.sqlite.bak",
        ]
        for ignore in (REPO_ROOT / ".gitignore", REPO_ROOT / "templates" / ".gitignore.template"):
            with self.subTest(ignore=ignore.name), tempfile.TemporaryDirectory() as tmp:
                repo = Path(tmp)
                self.assertEqual(run_git(repo, "init").returncode, 0)
                shutil.copyfile(ignore, repo / ".gitignore")
                for name in artifacts:
                    (repo / name).touch()
                (repo / "store.db.md").write_text("Database notes\n", encoding="utf-8")
                self.assertEqual(run_git(repo, "add", ".").returncode, 0)
                indexed = run_git(repo, "ls-files")
                self.assertEqual(indexed.returncode, 0)
                self.assertEqual(set(indexed.stdout.splitlines()), {".gitignore", "store.db.md"})
                self.assertEqual(run_hygiene(["--root", str(repo), "--staged"]).returncode, 0)

                self.assertEqual(run_git(repo, "add", "-f", *artifacts).returncode, 0)
                proc = run_hygiene(["--root", str(repo), "--staged"])
                self.assertEqual(proc.returncode, 1)
                for name in artifacts:
                    self.assertIn(f"{name}:0: forbidden_filename", proc.stderr)

    def test_oversized_file_default_and_custom_max_mb(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            big_file = root / "blob.bin"
            big_file.write_bytes(b"\x00" * (5 * 1024 * 1024 + 128))

            proc_default = run_hygiene(["--root", str(root)])
            self.assertEqual(proc_default.returncode, 1)
            self.assertIn("blob.bin:0: file_too_large", proc_default.stderr)

            proc_relaxed = run_hygiene(["--root", str(root), "--max-mb", "6.0"])
            self.assertEqual(proc_relaxed.returncode, 0, proc_relaxed.stderr)

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            medium_file = root / "medium.txt"
            medium_file.write_text("a" * 20_000, encoding="utf-8")

            proc_tight = run_hygiene(["--root", str(root), "--max-mb", "0.01"])
            self.assertEqual(proc_tight.returncode, 1)
            self.assertIn("medium.txt:0: file_too_large", proc_tight.stderr)

            proc_bad = run_hygiene(["--root", str(root), "--max-mb", "0"])
            self.assertEqual(proc_bad.returncode, 2)

    def test_local_blocklist_isolation_and_zero_echo(self) -> None:
        custom_term = "PrivateAlias" + "7741"
        pattern_probe = "CUSTOMPROJ" + "-90421"

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            blocklist = root / ".hygiene-local-blocklist.txt"
            blocklist.write_text(
                "# Local private rules\n\n"
                f"{custom_term}\n"
                r"regex:\bCUSTOMPROJ-[0-9]{5}\b" + "\n"
                r"iregex:\bforbid_code_[a-z]{3}\b" + "\n",
                encoding="utf-8",
            )
            (root / "clean.md").write_text("# Clean doc\nNo personal strings here.\n", encoding="utf-8")

            # Clean repo with untracked local blocklist must pass (blocklist does not self-flag)
            proc_clean = run_hygiene(["--root", str(root)])
            self.assertEqual(proc_clean.returncode, 0, proc_clean.stderr)
            self.assertIn("3 local rule(s)", proc_clean.stdout)

            # Dirty file matching plain text (different case) and regex must fail with zero echo
            (root / "notes.md").write_text(
                f"Author: {custom_term.lower()}\nRef: {pattern_probe}\nTag: FORBID_CODE_XYZ\n",
                encoding="utf-8",
            )
            proc_dirty = run_hygiene(["--root", str(root)])
            self.assertEqual(proc_dirty.returncode, 1)
            self.assertIn("notes.md:1: local_blocklist(line_3)", proc_dirty.stderr)
            self.assertIn("notes.md:2: local_blocklist(line_4)", proc_dirty.stderr)
            self.assertIn("notes.md:3: local_blocklist(line_5)", proc_dirty.stderr)

            combined = proc_dirty.stdout + "\n" + proc_dirty.stderr
            self.assertNotIn(custom_term, combined)
            self.assertNotIn(custom_term.lower(), combined)
            self.assertNotIn(pattern_probe, combined)
            self.assertNotIn("FORBID_CODE_XYZ", combined)

    def test_explicit_blocklist_errors_fail_closed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            missing = root / "does-not-exist.txt"
            proc_missing = run_hygiene(["--root", str(root), "--blocklist", str(missing)])
            self.assertEqual(proc_missing.returncode, 2)

            bad_bl = root / "bad-blocklist.txt"
            bad_marker = "BrokenRule" + "Marker99"
            bad_bl.write_text(f"regex:[unclosed_{bad_marker}\n", encoding="utf-8")
            proc_bad = run_hygiene(["--root", str(root), "--blocklist", str(bad_bl)])
            self.assertEqual(proc_bad.returncode, 2)
            self.assertNotIn(bad_marker, proc_bad.stdout + proc_bad.stderr)

    def test_staged_mode_and_blocklist_staging_protection(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            self.assertEqual(run_git(repo, "init", "-b", "main").returncode, 0)
            (repo / ".gitignore").write_text(".hygiene-local-blocklist.txt\n", encoding="utf-8")
            (repo / "clean.py").write_text("VALUE = 42\n", encoding="utf-8")
            # Dirty unstaged file should NOT affect --staged when only clean.py is staged
            probe_tok = "ghp" + "_" + ("Zz99Yy88Xx77Ww66Vv55")
            (repo / "unstaged_dirty.py").write_text(f"TOKEN = '{probe_tok}'\n", encoding="utf-8")

            self.assertEqual(run_git(repo, "add", ".gitignore", "clean.py").returncode, 0)
            proc_ok = run_hygiene(["--root", str(repo), "--staged"])
            self.assertEqual(proc_ok.returncode, 0, proc_ok.stderr)

            # Staging dirty file fails without echoing token
            self.assertEqual(run_git(repo, "add", "unstaged_dirty.py").returncode, 0)
            proc_dirty = run_hygiene(["--root", str(repo), "--staged"])
            self.assertEqual(proc_dirty.returncode, 1)
            self.assertIn("unstaged_dirty.py:1: token_github_classic", proc_dirty.stderr)
            self.assertNotIn(probe_tok, proc_dirty.stdout + proc_dirty.stderr)

            # Unstage dirty file, then force-stage .hygiene-local-blocklist.txt -> must be blocked
            self.assertEqual(run_git(repo, "rm", "--cached", "unstaged_dirty.py").returncode, 0)
            (repo / "unstaged_dirty.py").unlink()
            (repo / ".hygiene-local-blocklist.txt").write_text("PrivateAlias991\n", encoding="utf-8")
            self.assertEqual(run_git(repo, "add", "-f", ".hygiene-local-blocklist.txt").returncode, 0)

            proc_bl_staged = run_hygiene(["--root", str(repo), "--staged"])
            self.assertEqual(proc_bl_staged.returncode, 1)
            self.assertIn(".hygiene-local-blocklist.txt:0: forbidden_local_blocklist", proc_bl_staged.stderr)

            # Also verify --root catches a tracked local blocklist file
            proc_bl_root = run_hygiene(["--root", str(repo)])
            self.assertEqual(proc_bl_root.returncode, 1)
            self.assertIn(".hygiene-local-blocklist.txt:0: forbidden_local_blocklist", proc_bl_root.stderr)


class HookInstallerTests(unittest.TestCase):
    def test_installers_have_no_hardcoded_drive_paths(self) -> None:
        drive_rx = re.compile(r"(?i)\b[A-Z]:[/\x5c][A-Za-z0-9_.-]")
        for script_path in (INSTALL_PS1, INSTALL_SH):
            text = script_path.read_text(encoding="utf-8")
            self.assertIsNone(
                drive_rx.search(text),
                f"Hardcoded drive path found in {script_path.name}",
            )

    def test_powershell_ast_syntax(self) -> None:
        ps = find_powershell()
        if not ps:
            self.skipTest("PowerShell not available on this host")
        cmd = (
            "$tokens = $null; $errors = $null; "
            f"[void][System.Management.Automation.Language.Parser]::ParseFile('{INSTALL_PS1}', [ref]$tokens, [ref]$errors); "
            "if ($errors.Count -gt 0) { $errors | ForEach-Object { Write-Error $_.Message }; exit 1 }"
        )
        proc = subprocess.run([ps, "-NoProfile", "-Command", cmd], capture_output=True, text=True, check=False)
        self.assertEqual(proc.returncode, 0, proc.stderr)

    def test_posix_sh_syntax_and_lf_endings(self) -> None:
        raw = INSTALL_SH.read_bytes()
        self.assertNotIn(b"\r\n", raw, "install-hook.sh must use LF line endings")
        sh_bin = find_posix_sh()
        if not sh_bin:
            self.skipTest("POSIX sh not available on this host")
        proc = subprocess.run([sh_bin, "-n", str(INSTALL_SH)], capture_output=True, text=True, check=False)
        self.assertEqual(proc.returncode, 0, proc.stderr)

    def _verify_installer_and_live_commit(self, installer_cmd_builder) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "target_repo"
            repo.mkdir()
            self.assertEqual(run_git(repo, "init", "-b", "main").returncode, 0)

            # Copy repo_hygiene.py into target repo scripts/
            (repo / "scripts").mkdir()
            shutil.copy2(HYGIENE_SCRIPT, repo / "scripts" / "repo_hygiene.py")

            # Install hook
            proc1 = subprocess.run(installer_cmd_builder(repo, False), capture_output=True, text=True, check=False)
            self.assertEqual(proc1.returncode, 0, proc1.stderr + proc1.stdout)

            hook_path = repo / ".git" / "hooks" / "pre-commit"
            self.assertTrue(hook_path.is_file())
            hook_bytes = hook_path.read_bytes()
            self.assertFalse(hook_bytes.startswith(b"\xef\xbb\xbf"), "Hook must not contain UTF-8 BOM")
            self.assertNotIn(b"\r\n", hook_bytes, "Hook must use LF line endings")

            # Re-install idempotently
            proc2 = subprocess.run(installer_cmd_builder(repo, False), capture_output=True, text=True, check=False)
            self.assertEqual(proc2.returncode, 0, proc2.stderr + proc2.stdout)

            # Custom hook protection without force, backup + overwrite with force
            hook_path.write_text("#!/bin/sh\necho custom-hook\n", encoding="utf-8", newline="\n")
            proc_refuse = subprocess.run(installer_cmd_builder(repo, False), capture_output=True, text=True, check=False)
            self.assertNotEqual(proc_refuse.returncode, 0)

            proc_force = subprocess.run(installer_cmd_builder(repo, True), capture_output=True, text=True, check=False)
            self.assertEqual(proc_force.returncode, 0, proc_force.stderr + proc_force.stdout)
            self.assertTrue((repo / ".git" / "hooks" / "pre-commit.bak").is_file())

            # Live git commit: dirty file MUST be blocked by pre-commit hook
            secret_tok = "hf" + "_" + ("Ab12Cd34Ef56Gh78Ij90Kl")
            (repo / "dirty.py").write_text(f"HF = '{secret_tok}'\n", encoding="utf-8")
            self.assertEqual(run_git(repo, "add", "scripts/repo_hygiene.py", "dirty.py").returncode, 0)
            commit_dirty = run_git(repo, "commit", "-m", "test: dirty commit should fail")
            self.assertNotEqual(commit_dirty.returncode, 0, "pre-commit hook failed to block dirty commit")
            self.assertIn("token_huggingface", commit_dirty.stderr + commit_dirty.stdout)
            self.assertNotIn(secret_tok, commit_dirty.stderr + commit_dirty.stdout)

            # Remove dirty file and commit clean files -> MUST succeed
            self.assertEqual(run_git(repo, "rm", "--cached", "dirty.py").returncode, 0)
            (repo / "dirty.py").unlink()
            (repo / "clean.txt").write_text("clean content\n", encoding="utf-8")
            self.assertEqual(run_git(repo, "add", "clean.txt").returncode, 0)
            commit_clean = run_git(repo, "commit", "-m", "test: clean commit should pass")
            self.assertEqual(commit_clean.returncode, 0, commit_clean.stderr + commit_clean.stdout)

    def test_install_hook_ps1_end_to_end(self) -> None:
        ps = find_powershell()
        if not ps:
            self.skipTest("PowerShell not available on this host")

        def build_cmd(repo: Path, force: bool) -> list[str]:
            cmd = [ps, "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(INSTALL_PS1), "-RepoPath", str(repo)]
            if force:
                cmd.append("-Force")
            return cmd

        self._verify_installer_and_live_commit(build_cmd)

    def test_install_hook_sh_and_env_home_fallback(self) -> None:
        sh_bin = find_posix_sh()
        if not sh_bin:
            self.skipTest("POSIX sh not available on this host")

        def build_cmd(repo: Path, force: bool) -> list[str]:
            cmd = [sh_bin, str(INSTALL_SH), str(repo)]
            if force:
                cmd.append("--force")
            return cmd

        self._verify_installer_and_live_commit(build_cmd)

        # Also test VIBE_SHIP_KIT_HOME fallback when target repo has no local scripts/repo_hygiene.py
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "remote_kit_repo"
            repo.mkdir()
            self.assertEqual(run_git(repo, "init", "-b", "main").returncode, 0)
            proc = subprocess.run([sh_bin, str(INSTALL_SH), str(repo)], capture_output=True, text=True, check=False)
            self.assertEqual(proc.returncode, 0, proc.stderr + proc.stdout)

            env = {"VIBE_SHIP_KIT_HOME": REPO_ROOT.as_posix()}
            secret_tok = "ghp" + "_" + ("Qq11Ww22Ee33Rr44Tt55")
            (repo / "bad.txt").write_text(secret_tok + "\n", encoding="utf-8")
            self.assertEqual(run_git(repo, "add", "bad.txt").returncode, 0)
            commit_fail = run_git(repo, "commit", "-m", "test: blocked via VIBE_SHIP_KIT_HOME", env=env)
            self.assertNotEqual(commit_fail.returncode, 0)
            self.assertIn("token_github_classic", commit_fail.stderr + commit_fail.stdout)
            self.assertNotIn(secret_tok, commit_fail.stderr + commit_fail.stdout)


class RepoSelfIntegrityTests(unittest.TestCase):
    def test_repo_passes_own_check_hygiene(self) -> None:
        proc = run_hygiene(["--root", str(REPO_ROOT)], script=CHECK_HYGIENE_SCRIPT)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("0 issues", proc.stdout)

    def test_check_hygiene_matches_repo_hygiene(self) -> None:
        self.assertEqual(
            HYGIENE_SCRIPT.read_bytes().replace(b"\r\n", b"\n"),
            CHECK_HYGIENE_SCRIPT.read_bytes().replace(b"\r\n", b"\n"),
            "scripts/check_hygiene.py must stay synchronized with scripts/repo_hygiene.py",
        )

    def test_required_templates_and_no_github_workflows(self) -> None:
        required_files = [
            "README.md",
            "README_EN.md",
            "AGENTS.md",
            "CONTRIBUTING.md",
            "CHANGELOG.md",
            "LICENSE",
            ".gitignore",
            ".github/PULL_REQUEST_TEMPLATE.md",
            ".github/ci.yml.example",
            "scripts/repo_hygiene.py",
            "scripts/check_hygiene.py",
            "scripts/install-hook.ps1",
            "scripts/install-hook.sh",
            "templates/.hygiene-local-blocklist.example.txt",
            "templates/STYLE_GUIDE_CN.md",
            "templates/.gitignore.template",
            "templates/PULL_REQUEST_TEMPLATE.md",
            "templates/ci.yml.example",
            "templates/LICENSE.MIT",
            "templates/.env.example",
        ]
        for rel in required_files:
            with self.subTest(path=rel):
                self.assertTrue((REPO_ROOT / rel).is_file(), f"Missing required file: {rel}")

        self.assertFalse(
            (REPO_ROOT / ".github" / "workflows").exists(),
            ".github/workflows/ must not exist; keep workflow templates in ci.yml.example",
        )


if __name__ == "__main__":
    unittest.main()
