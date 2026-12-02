# 05 DevOps / CI/CD 设计

## 1. 现状总览（2026-12-02）

| 能力 | 状态 | 说明 |
|---|---|---|
| Git 远程 | 已就绪 | `https://github.com/OWNER/AIMultiTTS`，公开仓库，`main` 分支 |
| GitHub Actions CI | 已就绪 | `.github/workflows/ci.yml`：后端双版本矩阵、前端构建、Docker 构建、PR 标题治理 |
| 本地同款门禁 | 已就绪 | `bash scripts/check.sh`；可选 `.githooks/pre-commit` |
| Docker 部署 | 已就绪 | `Dockerfile`、`web/Dockerfile`、`docker-compose.yml`、nginx 反代 |
| 治理规范 | 已就绪 | `CONTRIBUTING.md`、`AGENTS.md`、验收矩阵、Issue/PR 模板 |
| 分支保护 | 已启用 | `main` 要求 5 个检查通过、1 人审批、禁止强推与删除；`enforce_admins=false` |
| Jira | 未连接 | 无 Jira 站点与凭据；项目键 `AIMTTS` 与提交规范已预留 |
| Grape | 本机已部署 | 镜像与四容器 + nginx 已启动，健康通过；`grape-kit` MCP 已安装，缺用户 API Key |
| LoopForge | 本机已部署 | 平台版 0.4.3 + MySQL 已启动，健康通过；管理员账号已初始化，缺个人 Token 与模型凭据 |

三个平台不是一回事，详见第 8 节。简单说：**Jira 管“要做什么”，GitHub Actions 管“代码是否合格”，Grape/LoopForge 管“由谁、按什么流程把事情做完”**。

重要事实：LoopForge Local（`loopforge-cli`）官方已宣布计划下线；本机部署的是**平台版**，不受影响。

## 2. 门禁分层

```
开发者 / Agent 本地
  └─ scripts/check.sh（ruff + pytest + 前端构建）
       └─ pre-commit（可选，快速版）
PR
  ├─ backend (py3.11 / py3.13)
  ├─ frontend（vue-tsc + vite build）
  ├─ pr-governance（标题规范 + Jira key）
  └─ docker（compose 校验 + 两个镜像构建）
合并到 main
  └─ 同一套 CI 再跑一次（push 触发）
部署
  └─ docker compose up -d --build
```

验收以 [`docs/acceptance-matrix.md`](acceptance-matrix.md) 为准；Agent 任务在 `AGENTS.md` 里被要求逐项给出证据。

## 3. GitHub Actions 与分支保护

CI 作业与缓存：

| 作业 | 检查 | 缓存 |
|---|---|---|
| `backend (py3.11/py3.13)` | `pip install -e ".[dev]"` → `ruff check` → `pytest -q` | pip / pyproject.toml |
| `frontend` | `npm ci` → `npm run build` | npm / web/package-lock.json |
| `pr-governance` | PR 标题 `<type>(AIMTTS-<n>): ...` 或 `[skip-jira]` | 无 |
| `docker` | `docker compose config -q` + 两个镜像构建 | 无 |

- 仓库已改为 public，分支保护 API 不再返回 403：
  `required_status_checks` 含上述 5 个检查且 `strict=true`，`required_pull_request_reviews` 为 1 人，`allow_force_pushes=false`、`allow_deletions=false`。
- `enforce_admins=false`，仓库管理员仍可绕过；日常PR应走正常审批，不要用 `--admin` 合并跳过门禁。
- 并发分组包含事件类型（`push` / `pull_request`）与 ref；同一分支同一事件的新运行取消旧运行，不同事件互不取消。
- 权限：`contents: read`，最小权限。

复核命令：

```bash
cd <项目根目录>
gh api repos/OWNER/AIMultiTTS/branches/main/protection \
  --jq '{checks:[.required_status_checks.checks[].context], reviews:.required_pull_request_reviews.required_approving_review_count}'
```

## 4. 项目自身的本地与容器运行

```bash
# 本地门禁
bash scripts/check.sh                    # 全量
CHECK_WEB=0 bash scripts/check.sh        # 快速版，pre-commit 使用

# 容器部署（默认镜像不含 kittenml，保持轻量）
docker compose up -d --build
# 后端 http://127.0.0.1:8787 ，Web http://127.0.0.1:8080
docker compose logs -f backend
docker compose down

# 需要真实 KittenTTS 出声时，显式开启重型依赖（torch + CUDA，>1 GB）
WITH_KITTEN=1 docker compose up -d --build
```

> 默认镜像只装核心依赖，`/v1/audio/speech` 会因为没有后端而返回 503；这是刻意选择，避免 CI 与部署被 1 GB+ 的 torch/CUDA 下载拖垮。开启 `WITH_KITTEN=1` 后需同时确保模型目录 `./kitten-tts-2-mini` 存在，并在页面同步音色。

后端容器以非 root 用户运行，SQLite 与音频缓存落在命名卷 `aimultts-data`；Web 容器由 nginx 把 `/api`、`/v1` 反代到 `backend:8787`，并支持 SPA 路由回退。

## 5. Jira 接入（待提供站点与凭据）

建议在本项目里统一使用项目键 **AIMTTS**，工作流保持轻量：

```
待办 → 进行中 → 待评审 → 完成
              ↘ 阻塞
```

- 字段映射：摘要 → PR 标题；验收标准 → `docs/acceptance-matrix.md` 编号；组件可选 `backend / frontend / infra / identity`。
- 命名约定见 `CONTRIBUTING.md`：分支 `feat/AIMTTS-12-voice-scoring`，提交与 PR 标题 `feat(AIMTTS-12): 音色评分`。
- Smart Commits：`AIMTTS-12 #comment 已完成状态机`、`AIMTTS-12 #time 2h`。
- 若用 Jira Cloud，可启用 GitHub 集成，在 Jira 面板直接看到分支、提交与 PR；无需在本仓库放任何 token。
- 不建议用 Jira webhook 直接触发流水线；优先复用 GitHub Actions 的 `workflow_dispatch` / `repository_dispatch`。

## 6. LoopForge（本机平台版）

### 6.1 实际部署状态

| 项 | 值 |
|---|---|
| 目录 | `<本机工作区>/LoopForge`（路径可用 `LOOPFORGE_DIR` 覆盖） |
| 版本 | `ghcr.io/tencent/loopforge:0.4.3`（镜像已在本地） |
| 启动 | `docker compose --profile platform up -d --wait` |
| Web | `http://127.0.0.1:8090` |
| 健康 | `GET /api/health` → `{"status":"ok"}` |
| 数据库 | MySQL `127.0.0.1:33315`，容器 `loopforge-mysql-1` |
| 管理员 | `<管理员账号>` 已初始化（首个账号自动为平台管理员） |

仓库根目录的 `scripts/local-platforms.sh` 提供 `start|stop|status|health` 四个动作，路径可用 `LOOPFORGE_DIR` / `GRAPE_DEPLOY_DIR` 覆盖。

**CLI 目录必须为可执行文件系统的挂载点。** `AGENTFLOW_RUNTIME_CLI_DIR` 默认跟随 `LOOPFORGE_DATA_DIR`；本机 `LOOPFORGE_DATA_DIR=/tmp/loopforge` 会被 Docker Desktop 挂成 `tmpfs,noexec`，按需安装的 CLI（如 Pi）能装但无法执行（`.bin/pi` 报 `Permission denied`）。已把 `compose.yaml` 的该变量改为独立的命名卷 `/data/cli`（`platform-data` 卷，ext4 可执行的 ext4 挂载），原文件备份为 `compose.yaml.bak-pi-cli`。改完需 `docker compose --profile platform up -d --force-recreate platform` 重建容器并重新触发 CLI 安装。

**LoopForge 没有内置大模型，靠外部 Agent CLI 执行。** 平台内置 10 个引擎：`codebuddy`、`codex`、`claude-code`、`opencode`、`cursor`、`agy`、`kimi`、`pi`、`dsh`（DeepSeek Harness）、`zcode`。镜像预装 `codex/codebuddy/dsh`，其余可从失败对话的「安装 CLI」按钮或 `POST /api/assistant/cli-install {engine}` 按需安装。真正开源、可自托管的是 **Pi（MIT，`@earendil-works/pi-coding-agent`，GitHub `earendil-works/pi`）** 与 **OpenCode（MIT，`opencode-ai`）**；Codex/Claude Code/CodeBuddy/Kimi/Cursor/Agy 是厂商 CLI，需对应账号或 API Key。本机现在已装好 Pi `1.7.0`，`GET /api/assistant/cli-install?engine=pi` 返回 `installed`。

**Pi 的实际位置。** Pi 不在宿主机 Windows 上，而在 LoopForge 容器 `loopforge-platform-1` 内：

| 项 | 值 |
|---|---|
| 容器内可执行 | `/data/cli/pi/current/node_modules/.bin/pi`（软链接 → `@earendil-works/pi-coding-agent/dist/bundle/cli.js`） |
| 版本 | Pi `1.7.0`，Node `v22.23.5` |
| 宿主机存储 | 命名卷 `loopforge_platform-data`，挂载点 `/var/lib/docker/volumes/loopforge_platform-data/_data` |
| 平台发现路径 | 环境变量 `AGENTFLOW_RUNTIME_CLI_DIR=/data/cli` |
| 配置目录 | 容器内 `~/.pi/agent`（可用 `PI_CODING_AGENT_DIR` 覆盖），凭据文件 `auth.json` |

**启动方式。** Pi 是按需 CLI，不是常驻服务：

```bash
# 交互式 TUI
docker exec -it loopforge-platform-1 /data/cli/pi/current/node_modules/.bin/pi

# 一次性非交互（脚本 / agent 调用）
docker exec loopforge-platform-1 /data/cli/pi/current/node_modules/.bin/pi -p "问题" --model <provider/model>
```

当前容器内 `/root/.pi/agent/` 不存在，也没有任何 `*_API_KEY` 环境变量，`pi --help` 会提示 `No models available`，必须先配置模型凭据才能实际发请求：

```bash
# 方式一：写入凭据到容器 ~/.pi/agent/auth.json
docker exec -it loopforge-platform-1 /data/cli/pi/current/node_modules/.bin/pi auth login <provider> --api-key

# 方式二：启动时注入环境变量，不落盘
docker exec -it -e OPENAI_API_KEY=... loopforge-platform-1 /data/cli/pi/current/node_modules/.bin/pi
```

要让 LoopForge 平台用 Pi 跑 agent 任务，除 CLI 本身可用外，还须在 `http://127.0.0.1:8090` 的个人设置里配置执行器模型凭据；平台的 agent 执行不继承宿主机环境变量。Pi 与 LoopForge 已经部署在一起，正是上一节 noexec 修复的结果。

**CLI_EXIT_NONZERO 诊断读法（2026-12-02 实例）。** 一次失败报告的关键字段：`engine=dsh`、`model=deepseek-v4.1-flash-1017`、`cliVersion=0.2.2-rc.1`、`endpoint=<第三方中转域名>`、`instanceId=<实例 ID>`、`platformVersion=(devel)`、`goVersion=go1.26.11`。根因在 `firstStderr`：`No usable native binding found for node-addon-require-builtin-linux-x64-gnu`，即 dsh 的原生插件 `require_builtin.node` 在该环境缺失，`MODULE_NOT_FOUND` 发生在进程启动前（`process.state=not_started`、`stdoutLines=0`）。第一次 attempt 的 `CodeBuddy session transcript is missing` 只是续接原生会话失败的回退步骤，`timeline` 里明确 `cli.resume_fallback` 后改用完整上下文新建会话，不是根因。该 `instanceId` 与第三方中转域名表明失败发生在另一套（devel）平台，不是本机 0.4.3：本地 dsh `0.2.2-rc.1` 能正常 `dsh --profile headless --help`，原生插件走的是 `node-addon-require-builtin-linux-x64-gnu/prebuilt/linux-x64-gnu-napi-v9.node`。处理方式是换引擎（如 Pi/OpenCode）或修复那套环境的 dsh 原生模块，与本地代码和 AIMultiTTS 无关。

### 6.2 接入步骤

1. 浏览器打开 `http://127.0.0.1:8090`，用 `<管理员账号>` 登录。
2. 在「接入方式 → 我的 Token」创建个人 Token（`afp_` 前缀，明文只显示一次）。
3. 在个人设置里配置执行器凭据（CodeBuddy / Codex / Claude Code 等的 API Key），再连接 GitHub 并选择 `OWNER/AIMultiTTS`。
4. 复制内置 LOOP 到本项目，建议节点链：

```
需求澄清（Agent，读 AGENTS.md + 验收矩阵）
  → 设计（Agent，产出改动点与验收编号）
  → 实现（Agent，在短分支上编码并补测试）
  → 确定性门禁（脚本：bash scripts/check.sh）
  → 人工审批门（人确认“角色音色锁定”等硬约束）
  → 提交 PR（CI 接管后续检查）
```

5. MCP 入口为 `http://127.0.0.1:8090/mcp`（Streamable HTTP），认证头 `Authorization: Bearer afp_<token>`；`GET /api/capabilities` 可列出公共 HTTP/MCP 操作。

仓库侧已为 Agent 备好：`AGENTS.md`（硬约束与工作流）、`docs/acceptance-matrix.md`（验收编号）、CI 作业（确定性脚本节点）。失败路由只回退到严格上游节点，避免 Agent 自己评审自己后直接合并。

> 平台通过宿主机 Docker socket 创建执行容器，适用于可信团队；不要把它直接暴露给不可信用户。

## 7. Grape（本机部署）

### 7.1 实际部署状态

| 项 | 值 |
|---|---|
| 目录 | `<本机工作区>/grape`（路径可用 `GRAPE_DEPLOY_DIR` 覆盖），compose 在 `deploy/` |
| 启动 | `cd deploy && docker compose --env-file ../.env up -d --wait` |
| Web/API | `http://127.0.0.1`（nginx 监听 80，反代四进程） |
| 进程 | server `38080` / event `38081` / worker `38082` / insight `38083`（容器内网） |
| 数据库 | SQLite（`DEVOPS_DB_BACKEND=sqlite`），数据卷 `grape-data` |
| 健康 | `GET /api/health` → `{"server":"ok"}` |
| MCP | `@grape-dev/grape-kit@0.5.2` 已安装到 `~/.workbuddy/mcp.json` 的 `mcpServers.grape-kit` |

注意：`.env` 位于仓库根目录，而 compose 插值默认读 `deploy/.env`，因此启动必须显式加 `--env-file ../.env`，否则报 `JWT_SECRET required`。

健康检查返回 `server_base_url_configured:false` 告警：`configs/server-config.json` 不存在，`server_base_url` 回落到 `http://localhost:3000`。纯本机手动触发可用；要让 GitHub OAuth 与 webhook 回访，必须创建该配置文件并填对外基址。

### 7.2 接入步骤

1. 浏览器打开 `http://127.0.0.1/app/#account/profile`，生成用户级 API Key（`grape_` 前缀，明文只显示一次）。
2. 配置环境变量（不要写进 `mcp.json`）：

```bash
export GRAPE_BASE_URL=http://127.0.0.1
export GRAPE_API_TOKEN=grape_xxx
npx -y @grape-dev/grape-kit@0.5.2 doctor --probe
```

3. 重启 WorkBuddy 会话后，`grape-kit` 工具即可触发与跟踪流水线。
4. 若要 GitHub OAuth 登录与 webhook：配置 `configs/oauth-providers.json` 的 client_id/secret（或走管理面写 DB meta）与 `configs/server-config.json` 的 `server_base_url`/`webhook_url`，回调地址必须与平台后台逐字节一致。
5. 流水线映射：`VOD → Issue → Coding → QA → SRE`，其中 QA/SRE 的确定性检查直接调用本仓库的 `scripts/check.sh` 与 GitHub Actions，避免 Agent 自证通过。

> 安装器在无参数情况下会探测并写入本机多个宿主配置（已观察到 opencode / workbuddy / codearts / officeace / dsh / codex / openclaw / hermes / atomcode）。如需只装 WorkBuddy，用 `npx -y @grape-dev/grape-kit install --target workbuddy`。

## 8. 工具分工（回答“和 Jira 一样吗”）

| 工具 | 定位 | 负责 | 不负责 |
|---|---|---|---|
| Jira | 需求台账 | 需求、验收标准、排期、进度追踪 | 代码检查、构建、Agent 调度 |
| Git / GitHub | 事实来源 | 版本、Issue/PR、CI 证据 | 需求排期 |
| GitHub Actions | 确定性门禁 | 测试、类型检查、镜像构建、PR 规范 | 需求理解、人工决策 |
| LoopForge | 交付流程编排 | 对话工作台 + 可复用 LOOP、角色分离、人工关口、产物留痕 | 替代 CI；需求台账 |
| Grape | 多 Agent 流水线 | VOD 建单 → Issue 分派 → Coding → QA → SRE，经验沉淀 | 音色身份的业务判断；需求台账 |

**三者重叠的部分**：Grape 和 LoopForge 都能分派 Agent、写代码、提 PR；Jira 与 GitHub Issue 都可作为需求入口。

**本项目的分工建议**：

- Jira（若接入）作为需求与验收标准的权威来源，PR 标题保留 `AIMTTS-<n>`；未接入时 GitHub Issue 顶替。
- GitHub Actions 始终是唯一确定性门禁；任何 Agent 平台都不得绕过 `scripts/check.sh` 与 5 个必需检查。
- LoopForge 作为 Phase 2 的主交付编排器：它的人工关口正好对应“角色音色确认后锁定”这条不可自动化的业务决策。
- Grape 作为旁路能力：用于 Issue 自动分诊、QA 审查与经验沉淀；**不要同时让 Grape 和 LoopForge 对同一 GitHub 仓库自动开 PR**，会造成重复流水线与冲突。需要切换时，禁用其中一个的 webhook 触发即可。
- 音色身份层（锁定/版本化）由项目代码与数据库负责，两个平台都只能调用，不能自行改写规则。

## 9. 还缺什么

| 缺口 | 影响 | 解决动作 |
|---|---|---|
| Jira 站点与凭据 | `pr-governance` 无法校验真实单号，目前用 `[skip-jira]` 放行 | 提供站点与项目键；或在仓库 Variables 设 `JIRA_REQUIRED=false` |
| Grape 用户 API Key | `grape-kit` 工具已安装但无法调用 | 在 `http://127.0.0.1/app/#account/profile` 生成 Key，写入环境变量 |
| Grape server_base_url | OAuth 登录与 webhook 回访失败 | 创建 `configs/server-config.json` 并填对外地址 |
| LoopForge 个人 Token | REST/MCP 均返回 401 | 在「接入方式 → 我的 Token」创建 `afp_` Token |
| LoopForge 执行器凭据 | Agent 节点无法运行 | 配置 CodeBuddy / Codex 等 CLI 的 API Key |
| 模型推理依赖 | 试听返回 503 | 安装 `kittenml` + `onnxruntime`，用 `WITH_KITTEN=1` 启动项目镜像 |

以上均为外部凭据或平台内配置；`scripts/local-platforms.sh`、MCP 条目、CI 门禁与分支保护已就绪。
