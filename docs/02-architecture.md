# 02 架构设计

## 1. 架构目标

- 身份与合成解耦：角色音色绑定是独立状态，不随模型调用变化。
- 离线优先、云端增强：同一套 API 与数据模型，部署形态可单机/容器/混合。
- 渐进式识别：先旁白后角色；先 provisional 后 locked；用户始终可覆盖。
- 可替换模型：新增 backend 不改 API 与身份层。

## 2. 总体分层

```mermaid
flowchart TD
    A[阅读 App / 通用客户端] --> B[接入层<br/>Legado HTTP TTS · Android TTS · OpenAI 兼容]
    B --> C[理解层<br/>预读窗口 · 分段 · 说话人识别 · 属性抽取]
    C --> D[身份层<br/>音色库 · 角色档案 · 绑定与锁定 · SQLite]
    D --> E[合成层<br/>Backend 路由 · 分句流式 · 音频缓存]
    E --> B
```

### 2.1 接入层

- `POST /api/tts`：Legado HTTP TTS 规则，`text` / `speed` → `audio/wav`；支持流式分块。
- `POST /v1/audio/speech`：OpenAI 兼容，供通用客户端。
- `GET /v1/voices`：音色目录。
- 管理接口：角色档案、音色试听、确认/覆盖、缓存统计。
- Android 系统 TTS 引擎（Phase 2）转发到同一网关。

### 2.2 理解层

- 输入：当前段落 + 预读窗口（来自阅读 App 预合成并发或 Book Sync 模块）。
- 输出：`Utterance`（文本、类型、说话人提示、位置）。
- 组件：`TextSegmenter` → `SpeakerResolver` → `AttributeExtractor`。
- 规则优先；LLM 适配器只处理低置信度样本，且不阻塞播放。

### 2.3 身份层（核心）

- `VoiceBank`：音色条目及标签、参考音频、许可证。
- `CharacterRegistry`：角色、别名、档案、置信度、证据数。
- `VoiceAllocator`：候选过滤、打分、锁定判定。
- 持久化：SQLite（本地）/ PostgreSQL（云端），Alembic 管理迁移。
- 不变式：`locked=1` 的角色，`voice_id`、`version`、`locked_at` 不可被自动流程修改。

### 2.4 合成层

- `TTSBackend` 适配器：KittenMini / Ming / ZONOS3。
- 路由规则：按 `voice_id` 中的 `model_id` 固定 backend；未指定时按语言与在线状态选择。
- 缓存：磁盘 LRU，键为 `hash(text + voice_id + speed + seed + version)`。
- 流式：按句切分，生成第 N 句时播放第 N-1 句。

## 3. 关键流程

### 3.1 首次朗读（旁白）

```mermaid
sequenceDiagram
    participant App as 阅读 App
    participant API as 接入层
    participant Ident as 身份层
    participant Syn as 合成层

    App->>API: POST /api/tts (text, speed)
    API->>Ident: resolve_voice(character_id=null)
    Ident-->>API: narrator_default
    API->>Syn: synthesize(text, narrator_default)
    Syn->>Syn: 查缓存 / 调用 backend
    Syn-->>API: WAV chunks
    API-->>App: audio/wav
```

### 3.2 预读识别与锁定

```mermaid
sequenceDiagram
    participant Pre as 预读窗口
    participant Seg as 理解层
    participant Reg as 角色档案
    participant Alloc as 音色分配
    participant DB as SQLite

    Pre->>Seg: 后续 N 段文本
    Seg->>Seg: 旁白/对白切分
    Seg->>Reg: 说话人候选 + 属性
    Reg->>Reg: 更新别名图与置信度
    alt 置信度 >= 0.85 且证据 >= 3
        Reg->>Alloc: 请求分配
        Alloc->>DB: 写入 voice_id, locked=1, version+1
    else 未达阈值
        Reg->>DB: 只更新档案，voice_id 留空
    end
```

### 3.3 端云路由

```mermaid
sequenceDiagram
    participant API as 接入层
    participant Ident as 身份层
    participant Local as 端侧 backend
    participant Cloud as 云端 backend

    API->>Ident: 取角色 voice_id
    Ident-->>API: model_id=ming-local, locked
    alt 本地可用
        API->>Local: synthesize
        Local-->>API: WAV
    else 本地不可用且允许云端
        API->>Cloud: synthesize（同 voice_id/seed）
        Cloud-->>API: WAV
    else 不允许云端
        API-->>API: 返回 503，不降级换音色
    end
```

关键约束：**不允许为了可用性而临时换音色**。降级只能失败或等待，不能破坏"音色即身份"。

## 4. 部署视图

### 4.1 离线单机

```
阅读 App (Android) --HTTP--> PC/手机上的 uvicorn 进程
                                  ├─ SQLite
                                  ├─ 磁盘缓存
                                  └─ KittenMiniBackend / MingBackend
```

### 4.2 云端容器

```
阅读 App --HTTPS--> Nginx ----> FastAPI 容器（多副本）
                                  ├─ PostgreSQL（共享角色档案）
                                  ├─ 对象存储/共享缓存
                                  └─ ZONOS3 / Ming backend
```

### 4.3 混合

本地网关优先；配置 `allow_cloud=true` 且角色音色在云端有相同 `voice_id` 时，才走云端。角色绑定数据库以本地为准，定期同步。

## 5. 架构决策记录（ADR）

| 编号 | 决策 | 理由 | 代价 |
|---|---|---|---|
| ADR-001 | 身份层独立成模块，不放在 backends | 锁定/版本/别名是业务状态，不是模型参数 | 多一层调用 |
| ADR-002 | 自动流程永不修改已锁定音色 | 用户核心需求：音色即角色唯一标识 | 需要显式解锁流程 |
| ADR-003 | `voice_id` 包含 model_id + 参考音频 + seed + 参数 | 跨模型/跨参数会导致同一角色变声 | voice_id 较长，需索引 |
| ADR-004 | 预读窗口依赖阅读 App 预合成并发 | 不改阅读 App 即可拿到未来文本 | 受 App 实现限制，Phase 2 补 Book Sync |
| ADR-005 | Phase 1 不上 Redis/Celery | 8 路并发 asyncio 足够 | 后期需要迁移任务队列 |
| ADR-006 | Fish Drama 3 / S2 Pro 不进入默认云端 backend | 授权限制对外 TTS 服务 | 放弃部分英文质量上限 |

## 6. 风险与缓解

| 风险 | 影响 | 缓解 |
|---|---|---|
| 阅读 App 不发送足够预读文本 | 角色识别滞后 | Book Sync 模块主动读取同一书源；先旁白后角色不影响播放 |
| 中文角色识别误判 | 错配音色 | provisional 状态可回退；用户确认前不锁定；别名图可人工修正 |
| 同一角色跨端模型不一致 | 声音漂移 | `voice_id` 绑定 model_id；云端必须同模型同参考 |
| 模型授权变化 | 云端服务合规风险 | 音色与 backend 记录许可证；启动前审计 |
| KittenTTS Mini 无中文 | 中文链路不可用 | 仅作英文旁白 backend；中文用 Ming/IndexTTS |
