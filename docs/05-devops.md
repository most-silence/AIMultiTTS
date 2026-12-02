# 05 DevOps / CI/CD 设计

## 1. 现状总览（2026-12-02）

| 能力 | 状态 | 说明 |
|---|---|---|
| Git 远程 | 已就绪 | `https://github.com/most-silence/AIMultiTTS`，`main` 分支 |
| GitHub Actions CI | 已就绪 | `.github/workflows/ci.yml`：后端双版本矩阵、前端构建、Docker 构建、PR 标题治理 |
| 本地同款门禁 | 已就绪 | `bash scripts/check.sh`；可选 `.githooks/pre-commit` |
| Docker 部署 | 已就绪 | `Dockerfile`、`web/Dockerfile`、`docker-compose.yml`、nginx 反代 |
| 治理规范 | 已就绪 | `CONTRIBUTING.md`、`AGENTS.md`、验收矩阵、Issue/PR 模板 |
| 分支保护 | 待执行 | 仓库设置命令见第 3 节，需 CI 首次运行后由管理员执行 |
| Jira | 未连接 | 无 Jira 地址/凭据；规范与接入点已预留 |
| LoopForge | 未部署 | 本机 8090 不可达，无执行器与模型凭据；仓库侧接入物已备好 |
| Grape | 未连接 | 本机 8000 不可达，无 Grape 地址与 API Key；WorkBuddy 安装命令已确认 |

**重要事实**：LoopForge Local（`loopforge-cli`）官方已宣布**计划下线、不再维护**（平台版本地部署不受影响）。因此不把 Local 作为长期流水线底座，推荐平台版 + MCP 接入。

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
| `pr-governance` | PR 标题 `<type>(AIMTTS-<n>): ...` | 无 |
| `docker` | `docker compose config -q` + 两个镜像构建 | 无 |

- 若尚未建 Jira 项目，可在仓库 Variables 加 `JIRA_REQUIRED=false` 临时关闭标题里的 Jira key 校验；单个无单据的 PR 可在标题加 `[skip-jira]`。
- 并发取消：group 包含事件类型（`push` / `pull_request`）与 ref，同一分支同一事件的新运行会取消旧运行；不同事件互不取消，避免 PR 排队时误杀 main 的 push 校验。
- 权限：`contents: read`，最小权限。

CI 首次成功运行后，由管理员执行分支保护（需要仓库 admin 权限）：

```bash
cd E:/AIProjetct/AIMultiTTS
gh api --method PUT repos/most-silence/AIMultiTTS/branches/main/protection \
  --input .github/branch-protection.json
```

效果：main 只允许 PR 合并、要求 1 人审批、要求上述 5 个检查通过、禁止强推和删除。

**当前阻塞**：本仓库是免费计划的私有仓库，GitHub 返回 `403 Upgrade to GitHub Pro or make this repository public to enable this feature`。分支保护配置已备好，需二选一后重试：升级到 GitHub Pro，或把仓库设为公开。在此之前，main 的防线只有 CI + 人工评审纪律，`pr-governance` 仍会在每个 PR 上运行。

## 4. 本地与容器运行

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

## 5. Jira 接入（待提供地址与凭据）

建议在本项目里统一使用项目键 **AIMTTS**，工作流保持轻量：

```
待办 → 进行中 → 待评审 → 完成
              ↘ 阻塞
```

- 字段映射：摘要 → PR 标题；验收标准 → `docs/acceptance-matrix.md` 编号；组件可选 `backend / frontend / infra / identity`。
- 命名约定见 `CONTRIBUTING.md`：分支 `feat/AIMTTS-12-voice-scoring`，提交与 PR 标题 `feat(AIMTTS-12): 音色评分`。
- Smart Commits：`AIMTTS-12 #comment 已完成状态机`、`AIMTTS-12 #time 2h`，Jira 会自动回填进度。
- 若用 Jira Cloud，可启用 GitHub 集成，在 Jira 面板直接看到分支、提交与 PR；无需在本仓库放任何 token。
- 若要用 webhook 触发流水线，优先复用 GitHub Actions 的 `workflow_dispatch` / `repository_dispatch`，不要把 Jira 凭据写进 CI 文件。

## 6. LoopForge 接入

### 6.1 不采用 Local 版

官方 `local/README.md` 明确写着：Local（`loopforge-cli`）计划下线，不再新增功能或发布版本；平台版不受影响。已有 Local 工作流可作为临时体验，但不作为本项目长期底座。

### 6.2 平台版本地部署（需你确认后执行）

前置：Docker + Docker Compose、Git、可用的 coding agent CLI（CodeBuddy / Codex / Claude Code 等）及模型凭据。

```bash
git clone https://github.com/Tencent/LoopForge.git
cd LoopForge
./start.sh                 # 以仓库 README 的启动方式为准
# 浏览器打开 http://localhost:8090，首个注册账号为管理员
```

接入步骤：

1. 在设置里新增执行器，选择已安装并配置好模型凭据的 CLI。
2. 绑定 GitHub 仓库 `most-silence/AIMultiTTS`（需要能访问私有仓库的凭据/应用授权）。
3. 用 MCP 把平台项目与 LOOP 暴露给编码助手，见官方 `docs/local/usage.zh-CN.md` 的「通过 MCP 连接 LoopForge」章节。
4. 创建本项目的交付 LOOP，建议节点链：

```
需求澄清（Agent，读 AGENTS.md + 验收矩阵）
  → 设计（Agent，产出改动点与验收编号）
  → 实现（Agent，在短分支上编码并补测试）
  → 确定性门禁（脚本：bash scripts/check.sh）
  → 人工审批门（人确认锁定音色等硬约束）
  → 提交 PR（CI 接管后续检查）
```

仓库侧已为 Agent 备好：`AGENTS.md`（硬约束与工作流）、`docs/acceptance-matrix.md`（验收编号）、CI 作业（确定性脚本节点）。失败路由只回退到严格上游节点，避免 Agent 自己评审自己后直接合并。

> 平台版默认会通过宿主机 Docker socket 创建执行容器，适用于可信团队；不要把它直接暴露给不可信用户。

## 7. Grape 接入

### 7.1 快速路径：WorkBuddy 里装 grape-kit（推荐先试）

前置：Node >= 20（本机 22.23.4 已满足）、一个可达的 Grape 服务端与用户级 API Key。

```bash
export GRAPE_BASE_URL=http://<grape-host>:8000
export GRAPE_API_TOKEN=grape_xxx
npx -y @grape-dev/grape-kit auth init --token grape_xxx --base-url http://<grape-host>:8000
npx -y @grape-dev/grape-kit doctor
npx -y @grape-dev/grape-kit install --target workbuddy
```

安装器会写入 `~/.workbuddy/mcp.json` 的 `mcpServers.grape-kit` 并附带技能；**凭据只走环境变量或 `~/.grape/config.json`，不要写进 mcp.json**。重启会话后即可用 `trigger` / `wait_task` / 任务状态 等工具触发和跟踪流水线。

### 7.2 自托管 Grape 服务

官方 README 给出 Windows 一键启动：

```powershell
git clone https://github.com/grape-dev/grape.git
cd grape
.\start.ps1                 # 最小依赖 + SQLite，打开 http://localhost:3000
npm install -g opencode     # 至少一个 Agent CLI
```

还需要配置：

- `configs/oauth-providers.json`：GitHub / GitCode 的 `client_id`、`client_secret` 与回调地址，Callback URL 必须与配置完全一致。
- `configs/server-config.json`：`server_base_url` 与 `webhook_url` 必须是外部可访问地址；纯 localhost 时 OAuth 回调无效。
- 官方当前主要入口是 **GitCode HTTP Webhook + GitHub OAuth**。本项目托管在 GitHub，正式接入前需确认 Grape 版本是否支持 GitHub Issue/PR webhook；若不支持，就用 7.1 的 `trigger` 从 Agent 手动发起流水线，CI 仍然照常跑。

流水线映射：`VOD → Issue → Coding → QA → SRE`，其中 QA/SRE 的确定性检查直接调用本仓库的 `scripts/check.sh` 与 GitHub Actions，避免 Agent 自证通过。

## 8. 工具分工

| 工具 | 负责 | 不负责 |
|---|---|---|
| Jira | 需求、验收标准、进度追踪 | 代码检查、构建 |
| Git / GitHub | 版本、PR、CI 证据 | 需求排期 |
| GitHub Actions | 确定性门禁（测试、类型、镜像、规范） | 需求理解、人工决策 |
| LoopForge | 需求 → 分支 → PR 的 SOP 与人工审批 | 替代 CI |
| Grape | Issue → 编码 → QA → 部署的多 Agent 编排 | 音色身份的业务判断 |

## 9. 还缺什么

要真正把 Jira / LoopForge / Grape 接上，需要你提供：

1. Jira 站点地址、项目是否已建（建议 key `AIMTTS`）、是否有 API token。
2. Grape 服务端地址与 `grape_...` API Key（或确认要自托管并配置 OAuth 应用）。
3. 是否部署 LoopForge 平台版，以及本机已装/可用的 coding agent CLI 和模型凭据。

拿到这三项后，剩下的接入工作就是把凭据放到环境变量、绑定仓库、建 LOOP/场景，不需要再改项目代码。
