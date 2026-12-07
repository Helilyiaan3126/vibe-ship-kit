# 洁净室防泄密发仓工具箱 (`vibe-ship-kit`)

[English](./README_EN.md) | **简体中文**

![Visibility: Public](https://img.shields.io/badge/Visibility-Public-1f6feb)
![Python: 3.10+](https://img.shields.io/badge/Python-3.10%2B-3776ab)
![Dependencies: Zero Stdlib Only](https://img.shields.io/badge/Dependencies-Zero%20Stdlib%20Only-0078d4)
![Tests: 18 Passed](https://img.shields.io/badge/Tests-18%20Passed-2ea043)
![License: MIT](https://img.shields.io/badge/License-MIT-8957e5)

> **一句话定位**：面向独立开发者与 Vibe Coder 的**零第三方依赖洁净室发仓与防泄密安检工具箱**。拉下本仓，5 分钟即可给任意项目配上「静态隐私/敏感文件/体积扫描 + 本地 `pre-commit` 双拦 + 个人敏感词本地隔离 + 双语开箱模板」。
>
> **为什么要造它（四道安检闸机同源类比）**：高频借助 AI 写代码时，测试脚本里的临时密钥、本机绝对路径、SQLite 缓存库、个人账号别名最容易随着一次 `git add .` 飞上公开仓库。`vibe-ship-kit` 把发仓流程做成海关出厂的四道闸机：第一道闸检查袋子里有没有违禁品和超重包裹（`repo_hygiene.py`），第二道闸按个人私密名单做本地静默核对（`.hygiene-local-blocklist.txt`，名单永远不出本机），第三道闸做高熵密钥与提交历史二次扫雷（`gitleaks`），第四道闸要求在空白目录盲拆跑通单测，确保交付物不依赖本机任何隐藏文件。

---

## 目录导航

- [一、核心能力一览](#一核心能力一览)
- [二、四门拦截架构与设计取舍](#二四门拦截架构与设计取舍)
- [三、5 分钟接入你的项目（Quick Start）](#三5-分钟接入你的项目quick-start)
- [四、CLI 参数与环境变量说明](#四cli-参数与环境变量说明)
- [五、仓库目录地图与忽略边界](#五仓库目录地图与忽略边界)
- [六、高频命令速查表（Cookbook）](#六高频命令速查表cookbook)
- [七、二次开发与已知边界](#七二次开发与已知边界)
- [八、配套文档索引与开源协议](#八配套文档索引与开源协议)

---

## 一、核心能力一览

| 能力域 | 解决什么问题 | 对应核心文件 |
| :--- | :--- | :--- |
| **零依赖静态安检引擎** | 仅靠 Python 3.10+ 标准库扫描全仓或暂存区，拦截常见 API 令牌、私钥头、硬编码凭据、本机路径、主机名、私有网段、危险文件名与超大文件，**绝不回显命中原文**。 | `scripts/repo_hygiene.py`、`scripts/check_hygiene.py` |
| **个人敏感词本地隔离** | 允许每位开发者把真实姓名、旧账号、客户代号或自定义正则留在 git-ignored 的 `.hygiene-local-blocklist.txt` 中，公有规则与个人规则物理隔离。 | `templates/.hygiene-local-blocklist.example.txt` |
| **跨平台 `pre-commit` 双拦** | Windows PowerShell 5.1/7+ 与 POSIX sh 双安装器，提交前串联运行 `repo_hygiene.py --staged` 与 `gitleaks protect --staged --no-banner --redact`。 | `scripts/install-hook.ps1`、`scripts/install-hook.sh` |
| **开箱即用发仓模板** | 提供通用开源版中文文档规范、`.gitignore`、PR 自检清单、GitHub Actions 示例、MIT 协议与安全 `.env.example` 占位符模板。 | `templates/*`、`.github/ci.yml.example` |
| **行为级离线单测** | 纯标准库 `unittest` 覆盖全部内置规则、零原文回显、黑名单隔离、跨平台安装器与真实临时仓库 `git commit` 端到端拦截。 | `tests/test_vibe_ship_kit.py` |

---

## 二、四门拦截架构与设计取舍

### 1. 四门拦截数据流

```mermaid
flowchart TD
    DEV["本地开发工作区<br/>(代码 / 文档 / 合成夹具)"] --> STAGE["git add 暂存待提交文件"]
    BL[".hygiene-local-blocklist.txt<br/>(本机私有规则, git-ignored)"] -. "只读加载, 严禁暂存" .-> G1
    STAGE --> G1["第一门: repo_hygiene.py --staged<br/>(文件名 / 体积 / 通用规则 / 本地黑名单)"]
    G1 -- "命中任一规则" --> BLOCK1["Fail-Closed 阻断提交<br/>仅输出 路径:行号:规则名 (零原文回显)"]
    G1 -- "0 issues" --> G2["第二门: gitleaks protect --staged --redact<br/>(高熵密钥与供应商指纹二次扫描)"]
    G2 -- "发现泄密" --> BLOCK2["阻断提交并脱敏报告"]
    G2 -- "no leaks found" --> COMMIT["生成本地 Git Commit"]
    COMMIT --> G3["第三门: 全仓 + 历史扫雷<br/>repo_hygiene.py --root . + gitleaks detect"]
    G3 --> G4["第四门: 空白临时目录盲拆复现<br/>python -m unittest discover -s tests -v"]
    G4 -- "全部通过" --> PUSH["安全推送至 GitHub"]
```

### 2. 为什么不直接用 `git filter-repo` 硬洗老历史，而推荐「洁净室白名单导出」

很多开发者发现旧仓库沾染了 `.env`、个人路径或本地数据库后，第一反应是用 `git filter-repo`（Git 历史重写工具）原地洗提交记录再强推（`git push --force`）。在实践里，这条路存在四类隐蔽风险：

1. **悬空对象与远端缓存残留**：即使本地改写了提交树，GitHub 上关联过的 Pull Request 引用、历史克隆副本与缓存快照仍可能保留旧 SHA（Secure Hash Algorithm，安全散列算法哈希值）对象。
2. **漏网文件与元信息漂移**：历史目录中混杂的实验日志、临时脚本、二进制截图往往分散在几十个提交里，按黑名单逐条删改极易遗漏。
3. **协作破坏面大**：强推重写历史会让所有已有分支与本地工作树全部失效，排查成本高于重切仓库。
4. **Fail-Closed（默认拒绝／宁可拦住也不误放行）原则失效**：洗历史是「黑名单思维」（假设自己找全了所有脏东西），洁净室导出是「白名单思维」（只把审核过的源码、文档与合成测试夹具复制到全新仓库，原工作目录保持只读）。

推荐的洁净室发仓流程只有四步：新建空白目录 → 显式白名单拷贝代码与脱敏模板 → 在新目录挂接 `pre-commit` 并通过四门安检 → `git init -b main` 生成干净首提交后推送。

### 3. `.hygiene-local-blocklist.txt` 本地隔离机制

开源工具仓自身**绝不能**硬编码作者的真实姓名、旧账号、私有组织或个人盘符正则，否则工具仓本身就成了隐私泄漏源。`vibe-ship-kit` 将规则严格拆成两层：

- **通用层（入库共享）**：写入 `scripts/repo_hygiene.py` 的 `BUILTIN_RULES`，只覆盖人人适用的通用密钥前缀、私钥头、危险文件名、常见内网段与超大文件限制。
- **个人层（本机私有）**：由用户在本地项目根目录维护 `.hygiene-local-blocklist.txt`（已写入 `.gitignore`）。扫描器运行到该目录时自动加载，同时遵守三条硬约束：
  1. **支持三种行语法**：纯文本行（不区分大小写子串匹配）、`regex:<表达式>`（原样编译 Python 正则）、`iregex:<表达式>`（不区分大小写正则）；空行与 `#` 注释行自动忽略。
  2. **零原文回显**：命中本地规则时，仅向 `stderr` 输出 `相对路径:行号: local_blocklist(line_N)`，绝不打印匹配到的内容，也不回显黑名单文件中的关键词。
  3. **自锁防误提**：在 `--staged` 模式下，如果用户不小心对 `.hygiene-local-blocklist.txt` 执行了 `git add -f`，扫描器会立刻以 `forbidden_local_blocklist` 阻断提交；在 `--root` 全仓扫描模式下，若该文件已被 Git 跟踪同样报错，仅在未跟踪（git-ignored）状态才作为本地输入跳过自检。

### 4. 内置通用规则与职责边界

| 防线类别 | 内置拦截内容 | 备注 |
| :--- | :--- | :--- |
| **高熵密钥前缀** | `ghp_...`、`gho_...`、`github_pat_...`、`hf_...`、`sk-...`、`sk-proj-...`、`sk-ant-...`、`AKIA...` / `ASIA...` | 仅报规则名，不回显密钥值 |
| **私钥与加密库语句** | `BEGIN <TYPE> PRIVATE KEY`、`SQLCipher PRAGMA key` 赋值语句 | 覆盖常见 RSA / EC / OpenSSH 私钥头 |
| **硬编码敏感赋值** | `api_key` / `password` / `secret_key` / `access_token` / `auth_token` 等非占位符字面量赋值 | 自动放行 `your-api-key`、`<...>`、`${...}`、`placeholder`、`fake-test-key` 等安全占位符 |
| **本机环境与私有网络** | Windows 用户目录路径（`<DRIVE>:\Users\<name>`）、`DESKTOP-*` 主机名、RFC 6598（CGNAT `100.64.x.x/10`）与 `*.ts.net` 域名 | 防止暴露本机用户名与内网拓扑 |
| **危险文件名** | `.env`（含 `.env.*`，仅放行 `.env.example` / `.env.sample` / `.env.template`）、`.hygiene-local-blocklist.txt`、`*cookie*`、`.secrets`、`id_rsa*`、`id_ed25519*`、`*.key`、`*.pem`、`*.pfx`、`*.p12`、`*.db`、`*.db-wal`、`*.db-shm`、`*.db-journal`、`*.sqlite*`、`*.exe`、`*.dll` | 按文件名即时阻断，无需读入大文件 |
| **超大文件体积拦截** | 默认单文件 `> 5.0 MiB`（`--max-mb` 可调） | 避免视频、模型权重、归档包污染 Git 对象库 |

---

## 三、5 分钟接入你的项目（Quick Start）

> **前置环境**：Python 3.10+、Git。推荐额外安装 [gitleaks](https://github.com/gitleaks/gitleaks) 启用第二道熵检双拦（未安装时 `repo_hygiene.py` 仍可独立运行，且可通过 `VIBE_SHIP_KIT_REQUIRE_GITLEAKS=1` 强制要求存在）。

### 1. 克隆本仓并先跑通自身测试

```bash
git clone https://github.com/Helilyiaan3126/vibe-ship-kit.git
cd vibe-ship-kit
python -m unittest discover -s tests -v
python scripts/check_hygiene.py --root .
```

### 2. 给任意新项目或已有项目加上四道防线

#### 方式 A：把扫描脚本拷贝进目标项目（推荐，协作者克隆即可用）

**Windows（PowerShell 5.1 / 7+）**：

```powershell
# 假设你的目标项目位于 $TargetRepo
$TargetRepo = ".\my-project"
New-Item -ItemType Directory -Force -Path "$TargetRepo\scripts", "$TargetRepo\.github" | Out-Null

Copy-Item ".\scripts\repo_hygiene.py" "$TargetRepo\scripts\repo_hygiene.py"
Copy-Item ".\templates\.gitignore.template" "$TargetRepo\.gitignore"
Copy-Item ".\templates\.hygiene-local-blocklist.example.txt" "$TargetRepo\.hygiene-local-blocklist.txt"
Copy-Item ".\templates\PULL_REQUEST_TEMPLATE.md" "$TargetRepo\.github\PULL_REQUEST_TEMPLATE.md"
Copy-Item ".\templates\ci.yml.example" "$TargetRepo\.github\ci.yml.example"

# 安装本地 pre-commit 双拦钩子
.\scripts\install-hook.ps1 -RepoPath $TargetRepo

# 首次全仓体检
python "$TargetRepo\scripts\repo_hygiene.py" --root $TargetRepo
```

**macOS / Linux / Git Bash（POSIX sh）**：

```sh
TARGET_REPO="./my-project"
mkdir -p "$TARGET_REPO/scripts" "$TARGET_REPO/.github"

cp ./scripts/repo_hygiene.py "$TARGET_REPO/scripts/repo_hygiene.py"
cp ./templates/.gitignore.template "$TARGET_REPO/.gitignore"
cp ./templates/.hygiene-local-blocklist.example.txt "$TARGET_REPO/.hygiene-local-blocklist.txt"
cp ./templates/PULL_REQUEST_TEMPLATE.md "$TARGET_REPO/.github/PULL_REQUEST_TEMPLATE.md"
cp ./templates/ci.yml.example "$TARGET_REPO/.github/ci.yml.example"

# 安装本地 pre-commit 双拦钩子
sh ./scripts/install-hook.sh "$TARGET_REPO"

# 首次全仓体检
python3 "$TARGET_REPO/scripts/repo_hygiene.py" --root "$TARGET_REPO"
```

#### 方式 B：多个仓库共享同一份本机工具仓（免重复复制脚本）

将环境变量 `VIBE_SHIP_KIT_HOME` 指向本地 `vibe-ship-kit` 克隆目录后，直接对各项目运行 `install-hook.ps1` 或 `install-hook.sh`。生成的 `pre-commit` 钩子会按以下顺序自动寻找扫描器：

1. `<REPO_ROOT>/scripts/repo_hygiene.py`
2. `<REPO_ROOT>/scripts/check_hygiene.py`
3. `$VIBE_SHIP_KIT_HOME/scripts/repo_hygiene.py`

---

## 四、CLI 参数与环境变量说明

### `scripts/repo_hygiene.py` 参数表

| 参数 | 类型 / 默认值 | 说明 |
| :--- | :--- | :--- |
| `--root <PATH>` | 路径（默认当前工作目录） | 指定要扫描的仓库根目录。 |
| `--staged` | 开关（默认关闭） | 仅扫描 Git 暂存区新增或修改的文件（`git diff --cached --diff-filter=ACM`），供 `pre-commit` 钩子调用。 |
| `--max-mb <FLOAT>` | 浮点数（默认 `5.0`） | 单文件最大允许体积（单位 MiB），必须大于 `0`。 |
| `--blocklist <PATH>` | 可选路径（默认自动探测） | 显式指定私有黑名单文件路径；未传时自动加载 `<root>/.hygiene-local-blocklist.txt`（若存在）。显式传入不存在路径时返回退出码 `2`。 |

### 退出码约定

| 退出码 | 含义 |
| :--- | :--- |
| `0` | 扫描通过，`0 issues`。 |
| `1` | 发现至少 1 处违规（详情输出至 `stderr`，仅含相对路径、行号与规则名）。 |
| `2` | 边界错误（目录不存在、`--max-mb <= 0`、显式 `--blocklist` 缺失、黑名单正则语法错误或 `git diff --cached` 执行失败）。 |

### 钩子运行期环境变量（参考 `templates/.env.example`）

| 环境变量 | 默认值 | 说明 |
| :--- | :--- | :--- |
| `VIBE_SHIP_KIT_HOME` | 未设置 | 当目标仓库内没有 `scripts/repo_hygiene.py` 或 `scripts/check_hygiene.py` 时，指向本机共享 `vibe-ship-kit` 目录。 |
| `VIBE_SHIP_KIT_REQUIRE_GITLEAKS` | `0` | 设为 `1` 时，若本机未安装 `gitleaks`，`pre-commit` 钩子直接阻断提交（严格双拦模式）。 |

---

## 五、仓库目录地图与忽略边界

```text
vibe-ship-kit/
├── scripts/
│   ├── repo_hygiene.py          # 核心零依赖静态安检扫描器（Python 3.10+ 标准库）
│   ├── check_hygiene.py         # 本仓自检同步副本（单测强制与 repo_hygiene.py 字节一致）
│   ├── install-hook.ps1         # Windows PowerShell 5.1/7+ pre-commit 安装器
│   └── install-hook.sh          # POSIX sh pre-commit 安装器（LF 换行）
├── templates/
│   ├── .hygiene-local-blocklist.example.txt  # 个人私有黑名单语法示例
│   ├── STYLE_GUIDE_CN.md        # 通用开源版中文文档与工程规范
│   ├── .gitignore.template      # 防泄密 .gitignore 模板
│   ├── PULL_REQUEST_TEMPLATE.md # 中文 PR 合并前自检模板
│   ├── ci.yml.example           # GitHub Actions 离线门禁模板
│   ├── LICENSE.MIT              # 通用 MIT 协议模板
│   └── .env.example             # 安全占位符环境变量模板
├── tests/
│   └── test_vibe_ship_kit.py    # 18 项行为级标准库单测（含真实 git commit 端到端测试）
├── .github/
│   ├── PULL_REQUEST_TEMPLATE.md # 本仓 PR 模板
│   └── ci.yml.example           # 本仓 CI 模板（刻意不放 .github/workflows/，防 token 缺 workflow scope）
├── AGENTS.md                    # AI 编程助手工程契约
├── CONTRIBUTING.md              # 中文协作与 PR 指南
├── CHANGELOG.md                 # 版本更新日志
├── README.md                    # 简体中文主文档
├── README_EN.md                 # 英文完整对照文档
├── LICENSE                      # MIT License © 2026 HeLilyian3126
├── .gitignore                   # 本仓忽略规则
└── .gitattributes               # 跨平台换行约定（.sh / .py 锁定 LF）
```

**严禁入库的本地运行期文件**：`.hygiene-local-blocklist.txt`、`.env` / `.env.*`（模板除外）、`.secrets`、`*cookie*`、`id_rsa*`、`id_ed25519*`、`*.key`、`*.pem`、`*.pfx`、`*.p12`、`*.db`、`*.db-wal`、`*.db-shm`、`*.db-journal`、`*.sqlite*`、`*.exe`、`*.dll`。

---

## 六、高频命令速查表（Cookbook）

```bash
# 1. 全仓静态安检（自动加载根目录 .hygiene-local-blocklist.txt）
python scripts/repo_hygiene.py --root .

# 2. 仅扫描当前 Git 暂存区（与 pre-commit 钩子一致）
python scripts/repo_hygiene.py --root . --staged

# 3. 调严单文件体积上限为 2 MB 并指定自定义黑名单文件
python scripts/repo_hygiene.py --root . --max-mb 2.0 --blocklist ../shared-blocklist.txt

# 4. 强制备份原有第三方 pre-commit 钩子并替换为 vibe-ship-kit 钩子
# PowerShell:
.\scripts\install-hook.ps1 -RepoPath . -Force
# POSIX sh:
sh scripts/install-hook.sh . --force

# 5. 推仓前配合 Gitleaks 做工作区 + 历史双重扫雷
gitleaks detect --no-git --source . --redact
gitleaks detect --source . --redact
```

---

## 七、二次开发与已知边界

### 提 PR 前必跑校验

```bash
python -m unittest discover -s tests -v
python scripts/check_hygiene.py --root .
gitleaks detect --no-git --source . --redact
```

### 已知边界与坦诚限制

1. **静态正则不能替代密钥轮换**：若真实密钥已经推送到公开远端，任何扫描器都无法撤回已被抓取的凭证，必须立即到对应云厂商吊销并轮换密钥。
2. **文件类型白名单扫描**：正文规则只读取常见源码与配置扩展名（如 `.py`、`.js`、`.ts`、`.md`、`.json`、`.yml`、`.toml`、`.sh`、`.ps1` 等），不解析加密压缩包或图片 EXIF（Exchangeable Image File Format，可交换图像文件格式）元数据；危险扩展名与超体积二进制由文件名与 `--max-mb` 门禁直接拦截。
3. **本机 `gitleaks` 默认软依赖**：为了坚持零依赖开箱可用，未安装 `gitleaks` 时 `pre-commit` 会运行 `repo_hygiene.py` 并输出告警；团队严格模式请将 `VIBE_SHIP_KIT_REQUIRE_GITLEAKS=1` 写入环境并在 CI 中启用 `.github/ci.yml.example`。
4. **未自动激活 `.github/workflows/`**：本仓刻意仅保留 `.github/ci.yml.example`，避免使用不含 `workflow` scope 的 GitHub Token 推送时被拒；启用云端 CI 步骤见 [CONTRIBUTING.md](./CONTRIBUTING.md)。

---

## 八、配套文档索引与开源协议

| 文档 | 用途 |
| :--- | :--- |
| [README_EN.md](./README_EN.md) | 同等深度英文文档 |
| [AGENTS.md](./AGENTS.md) | AI 编程助手目录归属与红线契约 |
| [CONTRIBUTING.md](./CONTRIBUTING.md) | 分支约定、本地钩子安装与 CI 启用步骤 |
| [CHANGELOG.md](./CHANGELOG.md) | 版本演进记录 |
| [templates/STYLE_GUIDE_CN.md](./templates/STYLE_GUIDE_CN.md) | 可直接复用到新项目的通用中文仓库规范 |

本项目基于 [MIT License](./LICENSE) 开源（Copyright © 2026 HeLilyian3126）。
