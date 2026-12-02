# AIMultiTTS

[![CI](https://github.com/most-silence/AIMultiTTS/actions/workflows/ci.yml/badge.svg)](https://github.com/most-silence/AIMultiTTS/actions/workflows/ci.yml)

面向小说/故事朗读的端云混合 TTS 服务。默认用"讲解画外音"朗读；随着预读文本积累，逐步识别角色并按性格、年龄、身份分配音色；**角色音色一经确认即永久锁定**，成为该角色的唯一声音标识。

## 当前状态

- Phase 0（技术栈、需求、架构、详细设计、开发指南、项目脚手架）**已完成**。
- Phase 1（旁白链路 + 音色库 + 手动角色绑定锁定）核心已完成，9 项测试通过。
- 前端管理台（Vue 3 + Vite + TS，音频工作台风格）已搭建并接入后端 API。
- DevOps：GitHub Actions CI（后端双版本矩阵 + 前端构建 + Docker 构建 + PR 治理）、Docker 部署、本地同款门禁与验收矩阵已就绪；仓库已公开，`main` 分支保护已启用。
- 本机 Grape（`:80`）与 LoopForge 平台版（`:8090`）已启动并通过健康检查；`grape-kit` MCP 已安装。Jira 与两个平台的 API 凭据仍待配置。
- 已克隆模型：`./kitten-tts-2-mini`（82M、16 语、118 固定音色，无中文、无克隆，仅用于英文旁白/固定音色朗读）。

## 文档摘要

### [00 技术栈](docs/00-tech-stack.md)

- Python 3.11 + `uv` + FastAPI/Uvicorn + Pydantic v2。
- SQLAlchemy 2.0 + Alembic + SQLite（云端可选 PostgreSQL），diskcache 做音频 LRU。
- jieba + 规则做中文分段/说话人识别；LLM 适配器仅用于低置信度兜底。
- 模型运行时：ONNX Runtime（CPU）、PyTorch（GPU 可选）；首个后端 `kittenml`。
- 明确暂不上 Redis/Celery/K8s；Fish Drama 3 / S2 Pro 不进入默认云端后端（授权限制对外 TTS 服务）。

### [01 需求规格](docs/01-requirements.md)

- 核心场景：首次旁白 → 角色出现 → 别名/档案逐步精确 → 确认锁定 → 年龄变化也不改音色 → 显式换音色生成新版本。
- 14 条功能需求：Legado HTTP TTS、OpenAI 兼容接口、默认旁白、几十种音色管理、分段、角色识别、音色分配、确认锁定、预读预合成、缓存、端云路由、Android TTS 引擎、管理界面、授权审计。
- 非功能需求：离线可用、端侧首段 P50 < 1.5s、≥50 音色、可复现、进程重启不丢绑定、8 路预合成并发、文本默认不出本地。
- 验收标准包含连续 3 章后主要角色音色未被自动改掉、锁定角色年龄变化音色不变、断网重启后绑定仍可用。

### [02 架构设计](docs/02-architecture.md)

- 四层：接入层 → 理解层 → 身份层 → 合成层。
- 三条关键时序：首次旁白、预读识别与锁定、端云路由。
- 端云路由硬约束：**不允许为了可用性临时换音色**，只能失败或等待。
- 6 条 ADR：身份层独立、自动流程不改锁定音色、`voice_id` 复合键、预读依赖 App 预合成并发、暂不上分布式、Fish 系模型不进默认云端。
- 风险：预读不足、角色误判、跨端模型漂移、授权变化、KittenTTS Mini 无中文。

### [03 详细设计](docs/03-detailed-design.md)

- 数据表：`projects`、`voices`、`characters`、`aliases`、`utterances`、`audio_cache`、`voice_assignments`。
- 核心接口：`TTSBackend`、`TextSegmenter`、`CharacterResolver`、`VoiceAllocator`、`AudioCache`、`GatewayService`。
- 角色置信度公式与音色评分公式；锁定状态机 `provisional → confirmed → locked`，revoice 生成新版本。
- 缓存键 `sha256(text|voice_id|speed|seed|backend_id|version)`；分句 100–200 字、20ms 淡出、预合成后续 3–5 句。
- API：`/api/health`、`/api/tts`、`/v1/audio/speech`、`/v1/voices`、`/api/characters`、`/api/cache/stats` 等。

### [04 开发指南](docs/04-development-guide.md)

- 环境准备、初始化、启动验证、Legado 规则导入、开发流程。
- 新增 backend / 新增音色 / 角色锁定调试 / Docker 部署 / 常见问题。
- 里程碑：Phase 0 已完成，Phase 1–4 待推进。

### [05 DevOps / CI/CD](docs/05-devops.md)

- 分层门禁：本地 `scripts/check.sh` → PR CI → main 再校验 → 容器部署。
- CI 作业：backend（Python 3.11/3.13）、frontend、pr-governance、docker。
- Jira 规范（项目键 `AIMTTS`）、LoopForge 平台版 SOP、Grape 的多 Agent 流水线映射。
- 工具分工：Jira 管需求，GitHub Actions 管确定性门禁，LoopForge 管带人工关口的交付流程，Grape 管 Agent 流水线；三者不互相替代。
- 本机部署状态：`scripts/local-platforms.sh {start|stop|status|health}`；LoopForge Local 已计划下线，采用平台版。

## 技术栈速览

| 层面 | 选择 |
|---|---|
| 语言/包管理 | Python 3.11 + uv |
| API | FastAPI + Uvicorn + Pydantic v2 |
| 存储 | SQLite + SQLAlchemy 2.0 + Alembic；diskcache 音频缓存 |
| NLP | jieba + 自研规则（LLM 可选兜底） |
| 模型 | ONNX Runtime / PyTorch；KittenMini → Ming → ZONOS3 |
| 部署 | Docker / docker-compose，云端可选 PostgreSQL |
| 质量 | pytest + pytest-asyncio + ruff |

## 架构速览

```
阅读 App ──HTTP TTS / 系统 TTS──> [接入层]
                                   ↓
                              [理解层] 预读窗口 · 分段 · 说话人 · 属性
                                   ↓
                              [身份层] 音色库 · 角色绑定 · 锁定 · SQLite
                                   ↓
                              [合成层] Backend 路由 · 分句流式 · 缓存
```

核心不变式：

1. `locked=1` 的角色，自动流程永不改 `voice_id` / `version` / `locked_at`。
2. `voice_id = model_id + 参考音频/embedding + seed + 参数`，跨模型不复用。
3. 旁白固定 `narrator_default`，不参与角色音色打分。

## 目录

```
AIMultiTTS/
├── .github/workflows/ci.yml  # CI：后端/前端/治理/镜像
├── docs/                     # 需求、架构、详细设计、开发指南、DevOps、验收矩阵
├── configs/                  # 配置样例
├── scripts/                  # 本地门禁与 PR 标题校验
├── src/aimultitts/           # 应用源码
│   ├── api/                  # HTTP 路由
│   ├── backends/             # TTS 模型适配器
│   ├── core/                 # 配置、数据库模型、schema
│   └── services/             # 网关、分段、角色解析、音色分配、缓存
├── tests/                    # 测试
├── web/                      # Vue 3 管理台 + nginx 容器
├── Dockerfile                # 后端镜像
├── docker-compose.yml        # 端云同构部署
├── AGENTS.md                 # 编码 Agent 的硬约束与工作流
├── CONTRIBUTING.md           # 分支/提交/PR 规范
└── kitten-tts-2-mini/        # 已克隆模型（.gitignore 排除）
```

## 快速开始

```bash
uv venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
uv pip install -e ".[kitten,dev]"
cp configs/config.example.yaml configs/config.yaml
uvicorn aimultitts.main:app --reload --host 127.0.0.1 --port 8787
curl http://127.0.0.1:8787/api/health
```

阅读 App（Legado / 阅读 3.0）HTTP TTS 规则：

```json
{
  "url": "http://127.0.0.1:8787/api/tts?text={{encodeURIComponent(speakText)}}&speed={{speakSpeed}}",
  "method": "GET",
  "contentType": "audio/wav"
}
```

开启"流式播放音频"与预合成并发（默认 8），服务端即可拿到预读窗口。

## 前端管理台

风格：音频工作台（左侧导航 + 角色音色表 + 右侧试听）。技术栈：Vue 3 + Vite + TypeScript。

```bash
cd web
npm install
npm run dev          # http://127.0.0.1:5173
npm run build        # 类型检查 + 生产构建
```

开发服务器已把 `/api` 和 `/v1` 代理到 `http://127.0.0.1:8787`，需先启动后端网关。四个页面：角色音色、音色库、预读分段、服务状态。

## DevOps 速用

```bash
bash scripts/check.sh              # 与 CI 同款的 ruff + pytest + 前端构建
docker compose up -d --build       # 后端 8787，Web 8080
bash scripts/check_pr_title.sh     # 本地校验 PR 标题（需 PR_TITLE 环境变量）
```

分支用 `<type>/AIMTTS-<n>-<slug>`，提交与 PR 标题用 `<type>(AIMTTS-<n>): ...`。详见 `CONTRIBUTING.md`、`AGENTS.md` 与 `docs/05-devops.md`。Jira / LoopForge / Grape 需要凭据才能实际接入，当前只完成了规范与接入点。

## Git

- 远程仓库：`https://github.com/most-silence/AIMultiTTS`（public）。
- 主分支：`main`，已启用分支保护：5 个必需检查 + 1 人审批，禁止强推与删除（见 `docs/05-devops.md`）。
- 模型权重与运行数据不入库，见 `.gitignore`。
- 首次提交：`docs: initialize design and scaffold`。
