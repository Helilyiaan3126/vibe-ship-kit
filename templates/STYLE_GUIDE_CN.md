# GitHub 仓库中文文档与工程规范 (`STYLE_GUIDE_CN.md`)

> 适用于个人开源项目、独立开发者工具箱及小团队协作仓库的通用中文文档与发仓规范模板。复制进新项目后，可按仓库定位微调篇幅与校验命令。

---

## 一、语言布局与命名约定

1. **中文主文档优先**：
   - `README.md` 为详尽的简体中文主文档。
   - 顶部紧接主标题放置双语切换栏：
     ```markdown
     [English](./README_EN.md) | **简体中文**
     ```
   - 紧接其后放置 3 至 5 枚简洁的 `shields.io` 状态徽章（例如 Visibility、运行环境、测试通过数、License、Data Hygiene）。
2. **同步英文伴生文档**：
   - `README_EN.md` 为英文对照文档，顶部放置 `English | [简体中文](./README.md)`。
   - **Public 公开仓**：`README_EN.md` 与中文版保持同等技术深度（架构图、Quick Start、配置表、模块说明、已知边界与开源协议），便于全球开发者检索与协作。
   - **Private 私有仓**：`README_EN.md` 保持准确精炼的英文概览、目录地图与 Quick Start。
3. **清理冗余双语碎片**：
   - 若将旧仓库从「英文主 `README.md` + `README_CN.md`」迁移为「中文主 `README.md` + `README_EN.md`」，迁移完成后删除冗余的 `README_CN.md`，并核查仓内所有 Markdown 链接确保无死链。

---

## 二、写作规范（渐进大白话、硬核工程真相、零空洞套话）

禁止使用「赋能、全栈一站式、无缝丝滑体验、极致优雅、革新型、全面打通」等空洞套话。每份 `README.md` 建议按以下九段骨架展开：

1. **一句话定位与真实痛点开篇（地图先行）**：
   - 用 `>` 引用块讲清两件事：一句话定位，以及这个工具解决什么真实踩坑。
   - 必要时用一个生活化同源类比讲清核心原理（例如「安检闸机分层拦截」「洁净室白名单出货」）。
   - 衍生改造仓或脱敏精简版，在顶部明说当前阶段与上游致谢（如 `Built on top of ...`）。
2. **目录导航**：带锚点的章节列表，方便长文跳转。
3. **核心能力一览**：用表格列出「能力域 | 它解决什么问题 | 对应核心文件」，所有文件名必须核对真实存在。
4. **系统架构与硬核机理深解（不降智、不阉割）**：
   - 至少包含 1 张 Mermaid 流程图或架构图（`flowchart LR` 或 `flowchart TD`）。
   - **Mermaid 语法铁律**：节点文字只要含括号 `()`、方括号 `[]`、斜杠 `/` 或 `<br/>`，节点标签必须用英文双引号包住，例如 `A["节点说明 (参数)"]`。
   - 讲清核心数据流、状态机、硬约束参数，以及确定性代码与人工/AI 编排的职责边界表。
   - **首次出现的英文术语与缩写**：顺手给出中文翻译与一句话解释，例如 `Fail-Closed（默认拒绝／宁可拦住也不误放行）`、`PII（Personally Identifiable Information，个人可识别信息）`。
5. **5 分钟零坑上手（Quick Start）**：
   - 给出陌生用户在空白机器上可直接复制粘贴的命令（克隆、安装或零依赖准备、跑通单测、跑通合成示例或自检）。
   - 若读取环境变量或配置文件，附 `.env.example` 字段说明表。
6. **仓库目录地图与忽略边界**：
   - 用 `text` 代码块画出真实目录树与模块职责，并明确列出严禁入库的本地运行期忽略项（`.env`、`.hygiene-local-blocklist.txt`、`*.db`、`*.key`、大媒体等）。
7. **高频操作速查表（Cookbook）**：
   - 列出真实 CLI 命令、API 或快捷脚本，所有参数与默认值必须与源码一致，不编造未实现的开关。
8. **二次开发、AI 助手协作与已知边界**：
   - 写清提 PR 前必须跑通的校验命令（单测、`scripts/repo_hygiene.py` 与 `gitleaks`）。
   - 坦诚列出已知边界、限制与非目标，不夸大覆盖范围。
9. **配套文档索引与开源协议**：
   - 索引表格指向 `AGENTS.md`、`CONTRIBUTING.md`、`CHANGELOG.md` 等，末尾附 `LICENSE`。

### 目标篇幅基准

- **Public 公开旗舰仓** `README.md`：180 至 350 行
- **Private 独立仓** `README.md`：140 至 260 行
- **Monorepo 工具集**：根 `README.md` 160 至 240 行，每个子工具 `README.md` 60 至 120 行

---

## 三、中文工程配套文件清单

每个新建或整理上云的仓库建议配齐以下文件（脱敏干净，不含个人隐私）：

| 文件 | 要求 |
| :--- | :--- |
| `AGENTS.md` | 写给 AI 编程助手的中文工程契约：目录归属、只读边界、验证命令与防泄密红线。 |
| `CONTRIBUTING.md` | 中文协作指南：分支命名（`feat/`、`fix/`、`docs/`）、Conventional Commits 约定、提 PR 前必跑测试与扫描门禁、以及说明如何把 `.github/ci.yml.example` 复制为 `.github/workflows/ci.yml`。 |
| `CHANGELOG.md` | 中文版本演进记录（如 `## [0.1.0] - YYYY-MM-DD`），记录首批上线能力与安全脱敏范围。 |
| `.github/PULL_REQUEST_TEMPLATE.md` | 中文 PR 自检清单（单测、脱敏扫描、无真数据或本机路径、双语文档同步）。 |
| `.github/ci.yml.example` | GitHub Actions 模板。当推送凭据暂缺 `workflow` scope 时不要直接建 `.github/workflows/`，避免远端拒绝推送。 |
| `scripts/repo_hygiene.py` | 零第三方依赖便携安检脚本（脚本自身绝不含个人敏感词字面量）。 |
| `.hygiene-local-blocklist.txt` | 本机私有敏感词清单，由 `.gitignore` 严格忽略，仓库内仅保留 `.hygiene-local-blocklist.example.txt`。 |
| `.env.example` | 全占位符环境变量模板，绝不放真实密钥。 |
| `LICENSE` | 明确开源协议（默认 MIT）；衍生项目必须保留上游版权声明并追加说明。 |
| `.gitignore` | 严格屏蔽 `.env`、`.hygiene-local-blocklist.txt`、虚拟环境、依赖缓存、数据库、密钥、Cookie 与本地数据目录。 |

---

## 四、强制脱敏与发仓四重门禁

1. **原始工作目录只读（洁净室导出）**：
   - 严禁直接在沾染真实数据或脏历史的旧工作目录上原地强推，应采用「新建洁净仓 + 显式文件白名单」方式整理上云。
2. **零敏感词与零本机路径残留**：
   - 仓库所有文件、注释、文档与测试用例不得包含真实用户名、真实邮箱、本机绝对路径（如 `<DRIVE>:\Users\<name>`）、`DESKTOP-*` 主机名、内网或覆盖网络段（如 RFC 6598 `100.64.x.x/10` 与 `*.ts.net`）、聊天软件账号标识、手机号以及未脱敏客户或组织真名。
   - 个人专属词条一律写入本机 git-ignored 的 `.hygiene-local-blocklist.txt`。
3. **单文件体积与二进制红线**：
   - Git 跟踪的单文件默认不得超过 `5 MB`（可通过 `--max-mb` 调整），严禁将 `.exe`、`.dll`、数据库文件、私钥文件与模型权重纳入仓库。
4. **推仓前四重自动化验真**：
   - 运行本机静态安检：`python scripts/repo_hygiene.py --root .` 返回 `0 issues`
   - 运行密钥熵检（工作区）：`gitleaks detect --no-git --source . --redact` 返回 `no leaks found`
   - 运行全套单测并在空白临时目录完成一次洁净室盲拆复现（不依赖本机外部路径）
   - `git commit` 后再次核验提交历史：`gitleaks detect --source . --redact` 返回 `no leaks found`
