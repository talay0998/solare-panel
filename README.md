# Solare 管理面板（Solare Panel）

一个跑在 Solare 容器里的自建管理面板：把多个 Solare 账号/容器、Instabox 沙盒、
Kaggle/Colab 免费 GPU、OpenHands、n8n、Tailscale 和几十个免费平台资源，
收进一个网页里统一看、统一管。FastAPI 后端 + React/htm 前端，无构建步骤，
复制文件就能跑。

![概览](docs/screenshots/overview.png)
![GPU 页](docs/screenshots/gpu.png)

## 项目用途

- 手里有多个 Solare 账号和容器时，不用逐个登录客户面板看状态、开关机。
- 免费资源（Instabox、Kaggle、Colab、OpenHands Cloud 等）分散在各平台，
  面板把账号、额度、状态集中展示，常用操作（看日志、跑命令、传文件）一处完成。
- 给 AI Agent 留了 MCP 接口（30 个工具），Agent 可以通过面板查状态、执行
  经确认的命令。

## 功能清单

- **多账号 Solare 管理**：me.solare.cc 管理 API 接入，服务器状态、CPU/内存/
  磁盘用量与配额条、地址/节点/运行时长，电源开/重启/关（确认弹窗）。
- **终端 / 文件多目标**：下拉选择本机、其他 Solare 容器（SSH/SFTP）、
  Instabox 沙盒（exec 通道）；终端白名单命令，文件浏览/上传/下载/编辑，
  密钥文件只显示名字、禁止读写删下载。
- **Instabox 双账号**：Google 与 GitHub 两个账号的 box 列表、状态、
  resume/suspend、exec 小窗。
- **Kaggle / Colab GPU**：Kaggle 每周 GPU/TPU 额度、我的 kernels、提交脚本
  任务（GPU T4x2/CPU）、查状态、下载 output；Colab 授权状态、用量、会话
  新建/停止、exec 代码。
- **OpenHands**：Cloud 免费沙盒入口（GitHub 登录、免费 DeepSeek 模型）+
  本地 CLI 次要区（手动确认才运行）。
- **AI Agent 页**：聊天（接自建 OpenAI 兼容网关）+ 任务模式。
- **MCP 服务**：30 个工具（状态查询、终端/文件、Instabox、Kaggle、Colab、
  OpenHands 等），危险工具需 confirm。
- **Tailscale 页**：节点列表与在线状态、ping。
- **平台资源页**：几十个免费平台的状态卡片（可用/受限/未知/停用）与直达链接，
  含自建 n8n 入口。
- **其他**：概览仪表盘（状态环、服务列表、账号卡）、日志页、Cloudflare/
  安全/运维只读页、响应式布局（手机可看）、深浅主题、GitHub/Gitee OAuth 登录
  （白名单）。

## 架构

```
浏览器 ──HTTPS──> Cloudflare Tunnel ──> panel_v3.py (FastAPI, :8080)
                                          ├─ static/ (React+htm 前端)
                                          ├─ ~/.panel/ 配置与密钥 (600)
                                          ├─ SSH/SFTP ──> 其他容器
                                          ├─ CLI 子进程 ──> instabox/kaggle/colab
                                          └─ 管理 API ──> me.solare.cc
panel_mcp.py (FastMCP, :8765) ── MCP 工具给 AI Agent
```

- 后端单文件 `panel_v3.py`，前端 `static/app.js` + `static/app.css`，
  平台 logo 本地托管在 `static/icons/`，无外部 CDN。
- 所有凭据运行时从 `~/.panel/` 下 600 权限文件读取，接口永不回传密钥值。

## 安装与配置

依赖：Python 3.10+，以及可选的 instabox / kaggle / google-colab-cli 命令行工具。

```bash
pip install -r requirements.txt
mkdir -p ~/.panel
cp config.example.json ~/.panel/config.json
chmod 600 ~/.panel/config.json
# 编辑 ~/.panel/config.json：改 user、password、session_key
bash start.sh 8080
# 打开 http://127.0.0.1:8080 登录
```

可选配置（按需，文件都放 `~/.panel/` 并 chmod 600）：

| 文件 | 用途 |
|---|---|
| `config.json` | 面板登录账号/密码/session_key |
| `targets.json` | 终端/文件远程目标（host/port/user/key_path） |
| `instabox-google.key` / `instabox-github.key` | Instabox 两账号 API key |
| `llm-gateway.key` | AI Agent 聊天网关 key |
| `mcp.json` | MCP token 与公开地址 |
| `platforms.json` | 平台资源页数据 |

环境变量：`PANEL_PUBLIC_URL`（面板公网地址）、`PANEL_LLM_BASE`（聊天网关地址）、
`PANEL_V3_PORT`（端口）。代码中的 `example.com` 均为占位，部署时改成自己的域名。

对外访问建议走 Cloudflare Tunnel（或任意反向代理 + HTTPS），不要直接把
8080 端口暴露公网。

MCP 服务单独启动：`python3 panel_mcp.py`（默认 127.0.0.1:8765）。

## 操作指南

1. 登录后先看「概览」：容器配额、服务状态、账号卡片一目了然。
2. 「Solare 账号」页填各账号凭据（加密落盘、永不回显），即可看服务器
   状态并开关机。
3. 「命令窗口 / 文件管理」顶部下拉选目标容器；终端只允许白名单只读命令，
   写操作请走文件页或 SSH。
4. 「GPU」页提交 Kaggle 脚本或开 Colab 会话前都会弹确认；Colab 用完记得停。
5. 危险操作（电源、提交任务、exec）都需要二次确认，这是故意的安全门。

## 安全说明

- 密钥文件一律 600 权限，运行时读取，接口只回「已设置」布尔值。
- 终端白名单、文件路径限制在目标 home 内、密钥文件（.env/credentials/
  *.key/.ssh 等）禁止读/写/删/下载。
- 登录失败限速锁定，会话 cookie HMAC 签名，OAuth 白名单。
- 本仓库已脱敏：域名、账号、IP 均为占位示例。部署时请换成自己的，
  不要把真实 `~/.panel/` 目录提交到任何仓库。

## 截图

见 `docs/screenshots/`（登录页、概览、GPU、Instabox）。

## License

MIT
