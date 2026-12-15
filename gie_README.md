# gie — GitHub + Gitee 统一上传 / 下载 / CI-CD

位置：`~/gie/gie.py`（容器内），命令入口 `~/bin/gie`（已在 PATH 之外，直接写 `~/bin/gie` 或 `~/.local/bin` 加 PATH 后 `gie`）。
纯标准库 Python（urllib + base64），无第三方依赖。

## 令牌
- GitHub：`~/.config/gh/hosts.yml` 的 `oauth_token`（账号 `talay0998`，scopes: repo, read:org, gist, codespace）；可被环境变量 `GITHUB_TOKEN` 覆盖。
- Gitee：`GITEE_TOKEN` 写入 `~/.env` 或 `~/gie/.env`（0600）；账号 `alim-talay`，PAT 名称 `Solare Panel GIE upload-download CI`，权限 `user_info / projects / hook`。

## 常用命令
```bash
~/bin/gie status                                  # 检查两平台令牌
~/bin/gie repo list gh | ge                       # 列出仓库
~/bin/gie repo create gh myrepo --private --desc "说明"
~/bin/gie ls gh talay0998/gie-demo [path]         # 列目录
~/bin/gie upload gh talay0998/gie-demo ./dist --remote release --branch main -m "发布"
~/bin/gie download gh talay0998/gie-demo release/app.tar.gz ./app.tar.gz
~/bin/gie download ge alim-talay/myrepo src ./src  # 递归下载目录
~/bin/gie rm gh talay0998/gie-demo old.txt
~/bin/gie sync gh talay0998/myrepo ge alim-talay/myrepo [--prefix sub] [-m "镜像同步"]
~/bin/gie ci list gh talay0998/myrepo             # 列出 Actions workflows / Gitee hooks
~/bin/gie ci run  gh talay0998/myrepo build.yml --ref main --input env=prod --watch
~/bin/gie ci run  ge alim-talay/myrepo <hook_id>  # 触发 Gitee Webhook 测试（push 事件 → Gitee Go 流水线）
~/bin/gie ci runs gh talay0998/myrepo --limit 5
```
平台参数：`gh`/`github` 或 `ge`/`gitee`；仓库参数一律 `owner/repo`。

## 说明
- 上传：GitHub 走 Contents API（PUT），Gitee 走 Contents API（新建 POST / 更新 PUT，自动取 sha）；>1MB 文件 GitHub 需改用 Git Data API，目前适合中小文件。
- 下载：单文件或目录递归；内容经 API 取回原始字节，二进制安全。
- CI：GitHub 用 `workflow_dispatch`，`--watch` 轮询结果；Gitee Go 无公开触发 API，用仓库 hook 的「测试」接口触发 push 事件（`ci list ge` 查看 hook_id，`projects`+`hook` 权限已具备）。
- 自测仓库：`talay0998/gie-demo`（私有），内含 `demo/gie_test.txt`。
