# 贡献指南 (`CONTRIBUTING.md`)

欢迎向 `vibe-ship-kit` 提交问题反馈、误报案例、新平台脚本改进或文档修订。本仓库坚持零第三方依赖、跨平台可用与零隐私残留，提交 PR 前请按以下规范完成自检。

## 1. 分支与提交约定

- 分支命名：
  - `feat/<short-name>`：新增扫描规则、CLI 选项或模板
  - `fix/<short-name>`：修复误报、漏报或跨平台兼容问题
  - `docs/<short-name>`：完善中英文文档与示例
  - `test/<short-name>`：补充边界行为测试
- 提交信息遵循 [Conventional Commits](https://www.conventionalcommits.org/)：
  - `feat: add --max-mb validation for negative values`
  - `fix: keep install-hook.sh POSIX compliant on dash`
  - `docs: clarify clean-room export steps in README`

## 2. 本地开发与钩子挂接

克隆仓库后，先把本仓自身的 `pre-commit` 钩子挂接好：

```powershell
# Windows (PowerShell 5.1 / 7+)
.\scripts\install-hook.ps1 -RepoPath .
```

```sh
# macOS / Linux / Git Bash
sh scripts/install-hook.sh .
```

若你有个人专属敏感词需要在本机额外拦截，复制示例文件到本地私有清单（已加入 `.gitignore`，切勿提交）：

```sh
cp templates/.hygiene-local-blocklist.example.txt .hygiene-local-blocklist.txt
```

## 3. 提 PR 前必跑门禁

确保以下四项检查全部通过：

1. 运行完整单元测试：
   ```bash
   python -m unittest discover -s tests -v
   ```
2. 运行本仓静态安检（必须输出 `0 issues`）：
   ```bash
   python scripts/check_hygiene.py --root .
   ```
3. 若修改了 `scripts/repo_hygiene.py`，确保同步复制到 `scripts/check_hygiene.py`。
4. 运行 Gitleaks 密钥扫描（工作区与提交历史均应 `no leaks found`）：
   ```bash
   gitleaks detect --no-git --source . --redact
   gitleaks detect --source . --redact
   ```

## 4. 在你的仓库启用云端 GitHub Actions CI

出于推送权限兼容考虑，本仓库默认将 CI 模板放在 `.github/ci.yml.example`（不直接占用 `.github/workflows/`）。当你确认本地推送 token 或 GitHub 账户具备 `workflow` 权限时，可按以下两步启用云端 CI：

```sh
mkdir -p .github/workflows
cp .github/ci.yml.example .github/workflows/ci.yml
git add .github/workflows/ci.yml
git commit -m "ci: enable GitHub Actions hygiene and test workflow"
```

## 5. 新增规则设计原则

- 通用规则（高熵密钥前缀、私钥头、危险文件名、常见内网段）才进入 `BUILTIN_RULES`。
- 个人账号、内部项目代号、私有客户名与本机盘符规则一律留给用户自己的 `.hygiene-local-blocklist.txt`，不进入主仓代码。
- 每条新规则都必须在 `tests/test_vibe_ship_kit.py` 中使用临时目录与动态拼接的合成夹具验证两件事：**确实能拦住**，且**stdout 与 stderr 绝不回显命中的原文**。
