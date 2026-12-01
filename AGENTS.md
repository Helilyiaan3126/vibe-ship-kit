# AGENTS.md（AI 编程助手工程契约）

本文件面向在本仓库工作的 AI 编程助手与自动化代理（T3 Code、Codex、Claude Code、Antigravity 等）。修改任何文件前，请先阅读并遵守以下边界。

## 1. 目录归属与职责

| 路径 | 职责 | 修改要求 |
| :--- | :--- | :--- |
| `scripts/repo_hygiene.py` | 零依赖核心安检扫描器（Python 3.10+ 标准库） | 严禁引入第三方依赖；严禁在 stdout/stderr 回显命中密钥或敏感词原文；修改后必须同步更新 `scripts/check_hygiene.py`。 |
| `scripts/check_hygiene.py` | 本仓自检使用的标准副本 | 与 `scripts/repo_hygiene.py` 保持字节一致，由单元测试强制校验。 |
| `scripts/install-hook.ps1`、`scripts/install-hook.sh` | Windows PowerShell 5.1/7+ 与 POSIX sh 的 `pre-commit` 安装器 | 严禁硬编码任何本机盘符或绝对路径；生成的 hook 必须为无 BOM 的 LF 换行。 |
| `templates/` | 面向开源用户的开箱模板（`.hygiene-local-blocklist.example.txt`、`STYLE_GUIDE_CN.md` 等） | 保持 100% 通用与零个人隐私，全部采用安全占位符。 |
| `tests/test_vibe_ship_kit.py` | 纯标准库 `unittest` 行为测试套件 | 脏夹具必须在 `tempfile.TemporaryDirectory()` 内动态拼接生成，严禁将真实形态的密钥字面量直接写死在源码中。 |
| `.github/ci.yml.example` | GitHub Actions 模板 | 严禁擅自创建 `.github/workflows/`，除非用户明确确认推送 token 具备 `workflow` scope。 |

## 2. 不可逾越的防泄密红线

1. **零个人隐私规则字面量**：本仓库是公开通用工具箱，任何文件、注释、示例、测试用例中都不得写入真实用户名、真实邮箱、旧账号 ID、私人组织名、本机盘符路径或私有仓库名。
2. **个人词表本地隔离**：一切个人专属拦截规则仅允许放在本机 git-ignored 的 `.hygiene-local-blocklist.txt` 中；禁止对该文件执行 `git add -f`。
3. **只报位置不报原文**：任何报错、日志、单测断言输出都不得打印命中的密钥或敏感字符串正文，仅输出 `相对路径:行号: 规则名`。
4. **单文件与二进制约束**：仓库内禁止提交 `.env`、`*cookie*`、`*.key`、`*.pem`、`*.db`、`*.sqlite*`、`*.exe`、`*.dll` 与超过 `5 MB` 的文件。

## 3. 提交前强制验证命令

每次修改完成后，必须依次运行并确认全部通过：

```bash
python -m unittest discover -s tests -v
python scripts/check_hygiene.py --root .
gitleaks detect --no-git --source . --redact
```

在提交之后、推送之前，追加历史扫描：

```bash
gitleaks detect --source . --redact
```

若修改了 `scripts/install-hook.ps1`，在 Windows 环境下额外执行 PowerShell AST（抽象语法树）解析校验，确认零语法错误。
