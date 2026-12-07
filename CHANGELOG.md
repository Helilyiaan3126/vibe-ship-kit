# 更新日志 (`CHANGELOG.md`)

本文件按 [Keep a Changelog](https://keepachangelog.com/zh-CN/1.1.0/) 风格记录 `vibe-ship-kit` 的可见变更。

## [Unreleased]

### 修复

- 扫描器、仓库和模板的 Git 忽略规则现覆盖 `*.sqlite*`、`*.db-wal`、`*.db-shm` 和 `*.db-journal`，避免 SQLite 事务文件随提交公开。

## [0.1.0] - 2026-12-01

### 新增

- **零依赖静态安检引擎**（`scripts/repo_hygiene.py` 与本仓同步副本 `scripts/check_hygiene.py`）：
  - 基于 Python 3.10+ 标准库实现，支持 `--root`、`--staged`、`--max-mb`（默认 `5.0` MiB）与 `--blocklist` 参数。
  - 内置通用防线：GitHub/HuggingFace/OpenAI/Anthropic/AWS 密钥前缀、PEM 私钥头、SQLCipher 密钥语句、非占位符硬编码赋值、Windows 用户目录路径、`DESKTOP-*` 主机名、RFC 6598 私有地址与 `*.ts.net` 域名、危险文件名与超大文件体积拦截。
  - 支持自动加载 git-ignored 的 `.hygiene-local-blocklist.txt`（纯文本不区分大小写、`regex:` 与 `iregex:`），并在 `--staged` 模式下强制禁止提交该本地清单本身。
  - 严格遵守「只报位置与规则名、绝不回显命中原文」输出不变量。
- **跨平台 `pre-commit` 双拦安装器**：
  - 提供 Windows PowerShell 5.1/7+（`scripts/install-hook.ps1`）与 POSIX sh（`scripts/install-hook.sh`）双脚本。
  - 优先调用仓内 `scripts/repo_hygiene.py` 或 `scripts/check_hygiene.py`，支持通过 `VIBE_SHIP_KIT_HOME` 指向共享工具仓；本机存在 `gitleaks` 时同步执行 `gitleaks protect --staged --no-banner --redact`。
  - 支持幂等重复安装与第三方已有钩子保护（`-Force` / `--force` 备份后替换）。
- **开源发仓标准模板集**（`templates/`）：
  - 提供 `.hygiene-local-blocklist.example.txt`、开源通用版 `STYLE_GUIDE_CN.md`、`.gitignore.template`、`PULL_REQUEST_TEMPLATE.md`、`ci.yml.example`、`LICENSE.MIT` 与 `.env.example`。
- **双语文档与离线单测**：
  - 提供完整简体中文 `README.md` 与同等深度英文 `README_EN.md`，配套 `AGENTS.md`、`CONTRIBUTING.md`、`.github/PULL_REQUEST_TEMPLATE.md` 与 `.github/ci.yml.example`。
  - 提供纯标准库 `tests/test_vibe_ship_kit.py`，覆盖全部内置规则、零原文回显、本地黑名单隔离、`--staged`、跨平台 hook 安装与真实临时仓库 `git commit` 端到端拦截。

### 安全与脱敏范围

- 本版本以洁净室白名单方式独立构建，仓内不含任何个人隐私规则字面量、真实密钥、真实路径或历史遗留数据。
