## 变更动机（Why）

- 说明本次 PR 解决的问题或新增的能力。

## 主要改动（What）

- 列出涉及的核心文件与行为变化。

## 合并前自检清单（必勾）

- [ ] 本地单元测试全部通过（`python -m unittest discover -s tests -v`）
- [ ] 仓库静态安检通过且 `0 issues`（`python scripts/repo_hygiene.py --root .`）
- [ ] Gitleaks 密钥扫描通过且 `no leaks found`（`gitleaks detect --source . --redact`）
- [ ] 确认未引入真实密钥、真实隐私数据、`.env`、`.hygiene-local-blocklist.txt`、数据库或本机绝对路径
- [ ] 若变更面向用户行为或 CLI 参数，已同步更新 `README.md` 与 `README_EN.md`
