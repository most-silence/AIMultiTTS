# AIMultiTTS

<picture>
  <source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="./assets/brand/banner-narrow-dark.svg">
  <source media="(max-width: 640px) and (prefers-color-scheme: light)" srcset="./assets/brand/banner-narrow-light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="./assets/brand/banner-wide-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="./assets/brand/banner-wide-light.svg">
  <img
    alt="AIMultiTTS：让每个角色，只有一个声音。为 Legado / 阅读 3.0 准备的中文小说 TTS，角色音色一经确认即永久锁定。"
    src="./assets/brand/banner-wide-light.svg"
    width="840">
</picture>

<strong>让每个角色，只有一个声音</strong> —— 中文小说 TTS：角色音色一经确认即永久锁定，跨章节不变声。

CI：GitHub Actions 在 PR 与 `main` push 上实测全绿（后端 Python 3.11/3.13、前端构建、PR 治理、Docker 构建）。

## 当前状态

- Phase 0（技术栈、需求、架构、详细设计、开发指南、项目脚手架）已完成。
- Phase 1（旁白链路 + 音色库 + 手动角色绑定与锁定）核心已完成，9 项测试通过。
- 前端管理台（Vue 3 + Vite + TypeScript，音频工作台风格）已搭建并接入后端 API。
- CI/CD：GitHub Actions 全绿、Docker 部署、本地同款门禁已就绪；仓库公开，`main` 分支保护已启用（5 个必需检查 + 1 人审批，禁止强推与删除）。
- 已克隆模型：`./kitten-tts-2-mini`（82M、16 语、118 固定音色，无中文、无克隆，仅用于英文旁白/固定音色朗读）。

## 核心特性

- **音色即身份**：`locked=1` 的角色，自动流程永不改 `voice_id`、`version`、`locked_at`；剧情里角色年龄/身份变化也不改。
- **渐进式识别**：先旁白后角色，从 `provisional → confirmed → locked`；用户始终可覆盖，换音色走显式 `revoice` 并保留版本历史。
- **端云混合**：同一套 API 与数据模型，本地离线优先、云端增强；切换时音色不变，不允许为可用性临时换音色。
- **可替换模型**：新增 backend 只需实现 `TTSBackend` 接口并在配置里注册，不改 API 与身份层。
- **授权可审计**：每个音色与 backend 记录许可证，云端按许可证过滤，不合规的不默认启用。

## 快速开始

```bash
uv venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
uv pip install -e ".[kitten,dev]"
cp configs/config.example.yaml configs/config.yaml
uvicorn aimultitts.main:app --reload --host 127.0.0.1 --port 8787
curl http://127.0.0.1:8787/api/health
```

Python 要求 3.11–3.13（`pyproject.toml` 为 `>=3.11,<3.14`）。配置可用 `AIMTTS_*` 环境变量覆盖，例如 `AIMTTS_SERVER_PORT`。

Docker 部署：

```bash
docker compose up -d --build       # 后端 8787，Web 8080
# 后端镜像默认不含 torch/CUDA；需要 Kitten 模型时加 --build-arg WITH_KITTEN=1
```

## 接入方式

### 阅读 App（Legado / 阅读 3.0）

网关接口为 `POST /api/tts`，参数 `text`、`speed` 以表单提交，返回 `audio/wav`。在 Legado / 阅读 3.0 的朗读引擎里新增「网络朗读」，URL 输入框填入下面整行（URL 与配置 JSON 用逗号拼接）：

```
http://127.0.0.1:8787/api/tts,{"method": "POST", "body": "text={{encodeURIComponent(speakText)}}&speed={{speakSpeed}}"}
```

`body` 对应服务端表单字段 `text`（朗读文本）与 `speed`（语速）。开启「流式播放音频」与预合成并发（默认 8 路），服务端即可拿到预读窗口用于角色识别。

### OpenAI 兼容接口

```bash
curl http://127.0.0.1:8787/v1/audio/speech \
  -H 'Content-Type: application/json' \
  -d '{"model":"kitten-mini","voice":"Eleanor","input":"Hello there.","speed":1.0}' \
  -o out.wav
```

`voice` 支持 `character:<id>`，直接使用该角色已锁定的音色；`response_format=pcm` 时返回 `audio/pcm`，否则返回 `audio/wav`。

## 使用场景

1. 首次朗读：所有旁白用默认音色 `narrator_default`。
2. 角色出现：对白首次出现时建立 provisional 角色，临时分配音色，不中断播放。
3. 逐步精确：别名（如「黛玉」「林妹妹」）与档案不断强化，置信度上升。
4. 确认锁定：达阈值或用户点击确认后写入 `voice_id` 并 `locked=1`；此后「十年后她老了」也不改音色。
5. 端云切换：离线用本地 CPU backend；有网且云端有相同 `voice_id` 时可路由到更高质量 backend，音色不变。
6. 手动覆盖：试听不满意可显式换音色，生成新版本，旧版本保留可回溯。

## 架构

四层解耦，身份状态独立于模型调用：

```
阅读 App ──HTTP TTS / 系统 TTS / OpenAI 兼容──> [接入层]
                                                ↓
                                         [理解层] 预读窗口 · 分段 · 说话人 · 属性
                                                ↓
                                         [身份层] 音色库 · 角色绑定 · 锁定 · SQLite
                                                ↓
                                         [合成层] Backend 路由 · 分句流式 · 缓存
```

- **接入层**：`POST /api/tts`（Legado）、`POST /v1/audio/speech`（OpenAI 兼容）、`GET /v1/voices`、管理接口；Android 系统 TTS 引擎（Phase 2）转发到同一网关。
- **理解层**：`TextSegmenter → SpeakerResolver → AttributeExtractor`，输出 `Utterance`；规则优先，LLM 仅处理低置信度样本且不阻塞播放。
- **身份层**：`VoiceBank`（音色/标签/参考音频/许可证）、`CharacterRegistry`（角色/别名/档案/置信度）、`VoiceAllocator`（过滤/打分/锁定判定）；SQLite 本地、PostgreSQL 云端可选，Alembic 迁移。
- **合成层**：`TTSBackend` 适配器（KittenMini / Ming / ZONOS3）；按 `voice_id` 中的 `model_id` 固定 backend；磁盘 LRU 缓存；按句流式（生成第 N 句时播放第 N-1 句）。

关键约束：**不允许为了可用性临时换音色**。本地不可用且不允许云端时返回 503，只能失败或等待，不能破坏「音色即身份」。

## 目录

```
AIMultiTTS/
├── .github/workflows/ci.yml  # CI：后端/前端/治理/镜像
├── configs/                  # 配置样例
├── scripts/                  # 本地门禁、PR 标题校验、本地平台控制
├── src/aimultitts/
│   ├── api/                  # HTTP 路由
│   ├── backends/             # TTS 模型适配器
│   ├── core/                 # 配置、数据库模型、schema
│   └── services/             # 网关、分段、角色注册、音色库、缓存
├── tests/                    # 测试（9 项）
├── web/                      # Vue 3 管理台 + nginx 容器
├── Dockerfile                # 后端镜像
├── docker-compose.yml        # 端云同构部署
├── AGENTS.md                 # 编码 Agent 的硬约束与工作流
└── CONTRIBUTING.md           # 分支/提交/PR 规范
```

设计、需求、调研资料与开发日志仅本地保存，供 LoopForge + Pi Agent 读取，不纳入版本库。

## 数据模型

| 表 | 说明 |
|---|---|
| `projects` | 一本书/一个故事 |
| `voices` | 音色库条目，`id` 即复合标识（model + 参考 + seed + 参数），含许可证与启用状态 |
| `characters` | 角色档案、置信度、证据数、`voice_id`、`locked`、`version`、`locked_at` |
| `aliases` | 角色别名与指代，`UNIQUE(character_id, alias)` |
| `utterances` | 已分段语句、说话人、音色与音频哈希 |
| `voice_assignments` | 换音色历史版本，`reason` 记录原因 |

约束：`locked=1` 时 `voice_id` 非空；自动流程禁止更新已锁定行的 `voice_id`/`version`/`locked_at`；显式 `revoice` 写入新 `version`，旧版本进历史表。

## 关键算法

- **分段**：按 `。！？；…` 断句；引号或「说道/问道/笑道…」判为对白；单块 100–200 字，块尾 20ms 淡出。
- **角色置信度**：`0.45×别名命中 + 0.30×显式说话标签 + 0.15×属性一致 + 0.10×近期密度`；证据数每次有效提及 +1。
- **音色评分**：`0.35×性格 + 0.25×年龄段 + 0.20×身份 + 0.10×未占用 + 0.10×质量先验`；先按语言/许可证/启用硬过滤；旁白始终用 `narrator_default`，不参与打分。
- **锁定状态机**：`provisional --(置信度≥0.85 且证据≥3)--> confirmed --(用户确认)--> locked --(显式 revoice)--> locked(version+1)`；自动流程只能推进到 `confirmed`。
- **缓存键**：`sha256(f"{text}|{voice_id}|{speed}|{seed}|{version}|{backend_version}")`；命中直接返回，未命中调用 backend 并写 LRU（默认上限 2048MB）。
- **预合成**：播放第 N 句时异步生成 N+1…N+3（配置 `ahead_count: 3`、`chunk_chars: 160`）。

## API 一览

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/api/health` | 服务状态、backend 加载情况、缓存统计 |
| POST | `/api/tts` | Legado HTTP TTS：`text`/`speed` → `audio/wav` |
| POST | `/v1/audio/speech` | OpenAI 兼容：`model`/`voice`/`input`/`speed`/`response_format` |
| GET | `/v1/voices` | 音色目录 |
| GET | `/api/voices` | 音色库列表 |
| POST | `/api/voices/sync` | 从各 backend 同步音色 |
| GET | `/api/characters` | 角色档案列表（可按 `project_id` 过滤） |
| POST | `/api/characters` | 创建/更新角色 |
| POST | `/api/characters/{id}/confirm` | 确认并锁定音色 |
| POST | `/api/characters/{id}/revoice` | 显式换音色，生成新版本 |
| POST | `/api/segment` | 文本分段与说话人提示 |
| GET | `/api/cache/stats` | 缓存命中率与条目数 |

统一错误体：`{"error": {"code": "VOICE_LOCKED", "message": "...", "param": "voice_id"}}`。状态码：400 参数错误、403 授权/锁定冲突、404 资源不存在、503 模型不可用。

## 技术栈

| 层面 | 选择 |
|---|---|
| 语言/包管理 | Python 3.11–3.13 + `uv` |
| API | FastAPI + Uvicorn + Pydantic v2 |
| 存储 | SQLite + SQLAlchemy 2.0 + Alembic；diskcache 音频缓存 |
| NLP | jieba + 自研规则（LLM 可选兜底） |
| 模型运行时 | ONNX Runtime（CPU）、PyTorch（GPU 可选） |
| 前端 | Vue 3 + Vite + TypeScript |
| 质量 | pytest + pytest-asyncio + ruff |
| 部署 | Docker / docker-compose，云端可选 PostgreSQL |

Phase 1 明确不上 Redis/Celery/K8s；Fish Drama 3 / S2 Pro 因授权限制不进入默认云端 backend。

## 模型与授权

| 模型 | 授权 | 定位 |
|---|---|---|
| KittenTTS 2 Mini | Apache-2.0 | 首个 backend，82M、CPU 可跑、118 固定音色；**无中文、无克隆**，仅英文旁白/固定音色 |
| Ming-3.0-tts-0.5B | MIT | 中文/方言、声音设计与克隆的候选 backend |
| ZONOS3-Mini | Apache-2.0 | 云端轻量后端，多语、可商用自托管 |
| Fish Drama 3 / S2 Pro | 自定义 | 授权限制对外 TTS 服务，不默认接入 |

音色库记录每个音色的来源与许可证，禁止未经授权克隆真人声音。

## 前端管理台

风格：音频工作台（左侧导航 + 角色音色表 + 右侧试听）。技术栈：Vue 3 + Vite + TypeScript。

```bash
cd web
npm install
npm run dev          # http://127.0.0.1:5173
npm run build        # 类型检查 + 生产构建
```

开发服务器已把 `/api` 和 `/v1` 代理到 `http://127.0.0.1:8787`，需先启动后端网关。四个页面：角色音色、音色库、预读分段、服务状态。

## 开发与治理

```bash
bash scripts/check.sh              # 与 CI 同款的 ruff + pytest + 前端构建
bash scripts/check_pr_title.sh     # 本地校验 PR 标题（需 PR_TITLE 环境变量）
bash scripts/local-platforms.sh    # 本地平台控制：start|stop|status|health|cli <引擎>
```

- 分层门禁：本地 `scripts/check.sh` → PR CI → `main` 再校验 → 容器部署。
- CI 作业：backend（Python 3.11/3.13 矩阵）、frontend（Node 22）、pr-governance、docker（compose 校验 + 双镜像构建）。
- 分支用 `<type>/AIMTTS-<n>-<slug>`，提交与 PR 标题用 `<type>(AIMTTS-<n>): ...`。
- 工具分工：Jira 管需求（项目键 `AIMTTS`），GitHub Actions 管确定性门禁，LoopForge 管带人工关口的交付流程，Grape 管多 Agent 流水线；三者不互相替代。Jira / LoopForge / Grape 需凭据才能实际接入，当前只完成规范与接入点。
- 后续开发通过本地 LoopForge + Pi Agent 进行，设计与调研资料仅本地读取，不入云端。详见 `CONTRIBUTING.md`、`AGENTS.md`。

## 验收标准

1. 配置 Legado HTTP TTS 规则后可连续朗读小说，旁白音色固定。
2. 对白首次出现生成 provisional 角色，不中断播放。
3. 连续 3 章后主要角色别名与档案可查询，音色未被自动改掉。
4. 手动锁定角色后修改其年龄描述再朗读，音色保持不变。
5. 手动换音色后旧版本仍可查询，新音频缓存键不同。
6. 断网重启服务后，已锁定角色与音色库仍可用。
7. `GET /api/health` 返回 backend 加载状态与缓存统计。

范围外：ASR、说话人分离、音乐生成、实时双向语音对话、模型训练/微调（Phase 4 再评估）、多租户计费。

## 品牌与素材

标识采用「**印·声**」概念：方形印面（闭合＝永久锁定）内一条起伏声线，声线末端落在一枚朱砂印点上——印章在中文语境里是落定、不可更改、世代沿用，与「音色一经确认即永久锁定」的内核同构。

| 用途 | 文件 |
|---|---|
| 图形标（主标 / 实心剪影 / 单色 alpha / 16px 专用形态） | `assets/brand/symbol.svg`、`symbol-solid.svg`、`symbol-mono.svg`、`symbol-16.svg` |
| 字标与组合 | `assets/brand/wordmark-latin.svg`、`wordmark-cn.svg`、`lockup-horizontal.svg`、`lockup-vertical.svg` |
| README 横幅（宽版 / 窄版 × 浅色 / 深色） | `assets/brand/banner-wide-{light,dark}.svg`、`banner-narrow-{light,dark}.svg` |
| 海报与 OG 图 | `assets/brand/poster-{landscape,portrait,square}.svg`、`og-image.svg` |
| 位图产物（PNG @1x/@2x、favicon、商店图） | `assets/brand/png/` |
| 安卓自适应图标（前景 / 背景 / 主题图标） | `assets/brand/android/{fg,bg,mono}.svg` |
| 设计令牌 / 规范 | `assets/brand/brand-tokens.css`、`brand-spec.md`（视觉）、`visual-spec.md`（视觉细则）、`experience-spec.md`（体验与版式） |

**色彩系统**（取文房矿物色域；冷色为工具层，暖色为内容层）。朱砂只承载「已锁定音色」语义，不进入 favicon、应用商店图标等基础设施资产。

| 角色 | 浅色 | 深色 | 用途 |
|---|---|---|---|
| 主色·松绿 | `#0E5C55` | `#17796E` / 文字 `#5FB3A6` | 主按钮、链接、选中态、焦点环 |
| 辅色·石青 | `#3C6E91` | `#6E9FC2` | 旁白/离线通道、次级数据可视化 |
| 强调·朱砂 | `#C2412A` | `#B0391F` / 文字 `#F0826E` | 已锁定音色徽标、品牌印点 |
| 宣纸阶 | `#FBF8F3` → `#D3C7B6` | `#131110` → `#39332E` | 界面底色与层次面 |
| 墨阶 | `#241F1B` → `#A79A8C` | `#F3EEE6` → `#6B6357` | 文字（正文对底色 ≥4.5:1） |

**字体**：品牌中文与标题用思源宋体 SC（仅 ≥32px），界面中文用思源黑体 SC，拉丁与数字用 IBM Plex Sans，等宽用 IBM Plex Mono——均为 SIL OFL 1.1，商用免费。

**安卓 App 图标复用**：后续安卓端替代系统 TTS 引擎时，直接复用这套资产，无需另做设计。

- 前景层 `android/fg.svg`：432×432 透明底，宣纸色单色剪影（实心圆角方 + 透明胶囊槽），印面 180×180px、r=36px，最远视觉半径 28.09dp（安全圆 33dp，余量充足），对背景对比 7.39:1。
- 背景层 `android/bg.svg`：432×432 墨绿 `#0E5C55` 纯色平铺，无渐变无细节，保证任意遮罩形状下都完整。
- 主题图标层 `android/mono.svg`：432×432 纯 alpha（RGB 恒为 0），供 Android 13+ 主题图标着色。
- 降级：桌面图标 ≥48px 用完整剪影；favicon 用满幅墨绿方 + 宣纸横槽的 16px 专用形态。

**素材生成与校验**（可复现）：

```bash
python scripts/brand-build.py        # 从参数重新生成全部 SVG
python scripts/brand-export.py       # 用系统浏览器栅格化为 PNG / ICO（含 sRGB 归一化与压缩）
python scripts/brand-render.py       # 用 Playwright 精确栅格化 PNG
python scripts/brand-bounds.py       # 校验所有 SVG 几何未越出 viewBox
python scripts/brand-check.py        # 结构、对比度、禁用元素等断言
```

改文案或配色只需改 `scripts/brandkit/params.py` 后重新生成；SVG 是唯一源文件，PNG 为导出产物（`brand-export.py` 依赖本机 Chrome/Edge，`brand-render.py` 依赖 Playwright）。

## Git

- 远程仓库：`https://github.com/OWNER/AIMultiTTS`（public，`OWNER` 按实际部署替换）。
- 主分支：`main`，已启用分支保护：5 个必需检查 + 1 人审批，禁止强推与删除。
- 模型权重、运行数据与本地调研资料不入库，见 `.gitignore`。
