# 00 技术栈选型

## 选型原则

1. **离线优先**：端侧必须能在无网环境完成朗读，云端只做增强与同步。
2. **贴近模型生态**：TTS 模型几乎都在 Python/ONNX/PyTorch 生态，避免跨语言胶水。
3. **身份层可持久化**：角色/音色绑定需要事务、版本、查询，不能只用 JSON 文件。
4. **渐进式复杂**：Phase 1 不引入 Redis/Celery/K8s，能用 asyncio + SQLite 解决就不上分布式。
5. **授权可审计**：每个 backend 和音色都要记录许可证，避免云端服务踩坑。

## 选定技术栈

| 层面 | 选择 | 理由 | 备选 / 暂缓 |
|---|---|---|---|
| 语言 | Python 3.11 | KittenML 要求 3.10+，IndexTTS 固定 3.11.13；3.11 兼容性最稳 | 3.12（部分 G2P/ONNX 依赖尚未全覆盖） |
| 依赖管理 | `uv` + `pyproject.toml` | 速度快，锁定依赖，`uv pip install -e ".[kitten,dev]"` 一条命令 | poetry（较慢）、requirements.txt（无分组） |
| API 框架 | FastAPI + Uvicorn | 异步、原生流式响应、Pydantic 校验、OpenAPI 自动生成 | Flask（流式弱）、gRPC（阅读 App 接入不便） |
| 数据校验 | Pydantic v2 | 与 FastAPI 一体，配置/请求/响应共用类型 | dataclasses（无校验） |
| 配置 | `pydantic-settings` + YAML 样例 | 环境变量 `AIMTTS_*` 可直接覆盖，适合 Docker | 纯 YAML（部署时改动麻烦） |
| ORM / 迁移 | SQLAlchemy 2.0 + Alembic | 角色、别名、音色、绑定需要关系与版本；Alembic 管结构演进 | 原生 sqlite3（后期维护成本高） |
| 数据库 | SQLite（本地）/ PostgreSQL（云端可选） | 单机零运维；云端量大再切 PG，SQLAlchemy 抽象一致 | MySQL（无必要） |
| 音频缓存 | `diskcache` + 本地目录 | LRU、过期、并发安全，缓存键直接对应生成参数 | Redis（Phase 1 不需要） |
| 中文分词/规则 | `jieba` + 自研规则 | 旁白/对白切分、说话人提示词抽取以规则为主 | spaCy 中文模型（体积大、收益低） |
| 属性抽取 | 规则优先 + OpenAI 兼容 LLM 适配器（可选） | 先跑通确定性规则；LLM 用于低置信度兜底 | 自训分类模型（数据不足） |
| 音频 I/O | `numpy` + `soundfile` | ONNX/PyTorch 输出 ndarray，直接写 WAV | pydub（依赖 ffmpeg） |
| 模型运行时 | ONNX Runtime（CPU）、PyTorch（GPU 可选） | KittenTTS Mini 默认 int8/int4 ONNX；Ming/IndexTTS 走 PyTorch | TensorRT（部署成本高） |
| 第一个 backend | `kittenml` | 已克隆模型，Apache-2.0，118 音色，CPU 可跑 | — |
| 中文克隆 backend | Ming-3.0-tts-0.5B（MIT） | 宽松授权、支持中文/方言、声音设计与克隆 | IndexTTS-2.5（B 站协议，商用受限） |
| 云端轻量 backend | ZONOS3-Mini（Apache-2.0） | 43 语、100M 激活、可商用自托管、实时 | Fish Drama 3/S2 Pro（授权限制对外 TTS 服务） |
| 并发/预取 | asyncio + `asyncio.Queue` | 阅读 App 自带预读并发，服务端只需排队与缓存 | Celery（Phase 3 再评估） |
| 日志 | 标准 `logging` + JSON formatter | 足够定位问题，避免过度设计 | structlog（可选） |
| 测试 | pytest + pytest-asyncio | 异步接口与后端适配器都能测 | unittest |
| 代码质量 | ruff | 格式 + lint 一体化 | black + flake8 |
| 部署 | Docker + docker-compose | 云端与本地一套镜像；模型权重挂载卷 | Kubernetes（Phase 4） |

## 明确不做的选择

- **不用 Node/Go 写主网关**：模型调用、G2P、音频处理都在 Python，跨进程会增加延迟和部署复杂度。
- **不上 Redis/Celery**：Phase 1–2 单机 asyncio 足够；阅读 App 本身已有预合成并发。
- **不把 LLM 放在关键路径**：角色识别先走规则 + 本地档案；LLM 只作为低置信度时的异步增强。
- **不默认接入 Fish Drama 3 / S2 Pro 做公开云服务**：其授权限制对外提供 TTS/克隆服务，且需要单独商用许可。

## 依赖分层

```
core        配置 / 数据库 / schema
backends    TTSBackend 接口 + KittenMiniBackend + MingBackend + ZONOS3Backend
services    TextSegmenter / CharacterResolver / VoiceAllocator / AudioCache / GatewayService
api         Legado HTTP TTS / OpenAI 兼容 / 管理接口
```

新增后端只需实现 `TTSBackend` 接口并在配置里注册，不改 API 层。
