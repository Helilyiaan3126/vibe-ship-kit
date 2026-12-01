## 变更动机（Why）

- 说明本次 PR 解决的问题或新增的能力。

## 主要改动（What）

- 列出涉及的核心文件、CLI 选项或模板调整。

## 合并前自检清单（必勾）

- [ ] 全套单元测试通过（`python -m unittest discover -s tests -v`）
- [ ] 本仓静态安检 `0 issues`（`python scripts/check_hygiene.py --root .`）
- [ ] Gitleaks 扫描 `no leaks found`（`gitleaks detect --source . --redact`）
- [ ] 未引入真实密钥、个人敏感词、`.hygiene-local-blocklist.txt`、本机盘符路径或真实隐私样例
- [ ] 若改动脚本行为、默认阈值或模板清单，已同步更新 `README.md`、`README_EN.md` 与 `CHANGELOG.md`
