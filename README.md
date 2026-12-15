# Solare Panel

Solare 多账号管理面板：Python + NiceGUI 单文件主程序（`panel_v2.py`）+ 工具集成库（`tools.py`），覆盖云沙盒、云应用、GPU 队列、备份存储、GitHub / Gitee OAuth 登录与终端等能力。

> 仓库为私有仓库；所有密钥、令牌、密码均不随代码提交，统一存放在 Turso 临时密钥库表 `app_secrets`（见下文「密钥管理」）。

## 目录结构

| 文件 | 说明 |
| --- | --- |
| `panel_v2.py` | 面板主程序：登录（密码 + TOTP + GitHub / Gitee OAuth）、安全设置、日志、云平台卡片、终端等 |
| `tools.py` | 平台集成库：Cloady、Freestyle、InstaBox、Lightning AI、Modal、Wasmer、Render、Upstash、CockroachDB、Turso、Simular Box、GPU 队列等 |
| `logstore.py` | 面板日志（SQLite，`.panel/logs.db`） |
| `solare_api.py` | Solare 服务器开关机脚本（账号从环境变量 `SOLARE_ACCOUNTS` 读取） |
| `gie.py` | GitHub / Gitee 上传下载与 CI/CD 触发 CLI（`gie_README.md` 为说明） |
| `keydb.py` | 临时密钥库 CLI：收集本机配置中的密钥并同步到 Turso `app_secrets` 表 |
| `replicas_wrapper.sh` | Replicas Desktop（Electron）容器内用户态启动包装脚本 |
| `init.sh` | 容器自启动脚本（Caddy、opencode web、Tailscale） |
| `Caddyfile` | Caddy 反向代理示例配置 |

## 部署（Python 容器 /home/container）

1. 上传 `panel_v2.py`、`tools.py`、`logstore.py` 到 `/home/container`。
2. 准备 `.panel/config.json`（权限 600），至少包含：`user`、`pass_hash`、`pass_salt`、`session_key`、`totp_secret`，以及可选的 `github_*` / `gitee_*` OAuth 配置。
3. 密钥写入 `~/.env`（600）：如 `CLOADY_TOKEN_COLDAY1/2`、`FREESTYLE_API_KEY`、`INSTABOX_API_KEY`、`LIGHTNING_API_KEY`、`MODAL_TOKEN_ID/SECRET`、`BOX_TOKEN` 等。
4. 启动 / 重启：

```bash
pid=$(pgrep -f '^python3 panel_v2.py' | head -1); [ -n "$pid" ] && kill $pid; sleep 2
setsid env PYTHONUNBUFFERED=1 TZ=CST-8 python3 panel_v2.py >> .panel/panel_v2.log 2>&1 </dev/null &
```

5. 语法检查：`python3 -m py_compile panel_v2.py tools.py logstore.py gie.py`。

## 安全与密钥管理

- 代码中**不含**任何明文密钥：`tools.py` 的默认值已清空，改为读取环境变量；`solare_api.py` 从 `SOLARE_ACCOUNTS` 环境变量读取账号；`init.sh` 的 opencode 密码从 `OPENCODE_SERVER_PASSWORD` 读取。
- 面板运行配置仍在容器 `~/.panel/config.json`（600）与 `~/.env`（600），修改前保留 `.bak-*` 备份。
- 临时集中存放：Turso（libSQL）数据库 `solare` 的表 `app_secrets(name, value, source, note, updated_at)`。

### keydb 用法

```bash
python3 ~/keydb.py sync          # 收集 ~/.panel/config.json、~/.env、gh token 等并 upsert
python3 ~/keydb.py list          # 仅列名称/长度/来源/时间，不显示值
python3 ~/keydb.py get <name>    # 读取单个值
python3 ~/keydb.py set <name> <value>
python3 ~/keydb.py del <name>
```

连接配置位于 `~/.config/turso/keydb.json`（600，含 `url` 与 `token`，也可用环境变量 `TURSO_DB_URL` / `TURSO_DB_TOKEN` 覆盖）。

`app_secrets.name` 命名约定：

| 前缀 | 来源 |
| --- | --- |
| `panel.*` | 面板配置中的 OAuth secret、密码哈希/盐、会话密钥、TOTP 密钥、GPU token |
| `env.*` | 容器 `~/.env` 中的平台 API Key |
| `gh.oauth_token` | GitHub CLI 令牌（talay0998） |
| `code.*` | 原先硬编码在 `tools.py` 的第三方平台密钥（Supabase、Reducto、FreeTTS、Wasmer、Render、Upstash、CockroachDB、Turso、Freestyle、InstaBox、Lightning、Modal、Cloady、n8n、Simular） |
| `solare.*` | Solare 平台账号密码 |
| `opencode.password` | opencode web 登录密码 |

> 该库为「临时存储」：确认新环境配置完成后，可清空 `app_secrets` 或轮换相关密钥。

## 第三方登录配置

| 平台 | 回调地址 | scope | 允许列表字段 |
| --- | --- | --- | --- |
| GitHub | `/auth/github/callback` | `read:user user:email` | `github_allowed` |
| Gitee | `/auth/gitee/callback` | `user_info emails` | `gitee_allowed` |

在面板「安全设置」中填写 Client ID / Secret、允许用户名或邮箱并启用即可。

## gie（GitHub / Gitee 上传下载与 CI）

- GitHub：读取 `~/.config/gh/hosts.yml` 的 token（或 `GITHUB_TOKEN`）。
- Gitee：读取环境变量 `GITEE_TOKEN`。
- 常用命令见 `gie_README.md`。

## Replicas Desktop（容器用户态安装）

- 程序解包在 `~/.local/opt/Replicas`，依赖库在 `~/.local/opt/rep-libs`。
- 启动器为 `~/bin/replicas`（调用 `replicas_wrapper.sh`）：设置 `LD_LIBRARY_PATH`、`XDG_DATA_DIRS`、`LD_PRELOAD`（xkb 路径修正），无 `DISPLAY` 时自动启动 `Xvfb :99`，并附加 `--no-sandbox`。
