# 03 详细设计

## 1. 模块划分

```
src/aimultitts/
├── api/            # HTTP 路由与请求/响应模型
├── backends/       # TTSBackend 适配器
│   ├── base.py
│   ├── kitten_mini.py
│   ├── ming.py        # Phase 1 实现
│   └── zonos3.py      # Phase 3 实现
├── core/           # 配置、数据库模型、schema
│   ├── config.py
│   ├── db.py
│   ├── models.py
│   └── schemas.py
├── services/       # 业务服务
│   ├── gateway.py
│   ├── segmenter.py
│   ├── resolver.py
│   ├── allocator.py
│   └── cache.py
└── main.py
```

## 2. 数据模型

| 表 | 字段 | 说明 |
|---|---|---|
| `projects` | `id TEXT PK`, `title`, `source_uri`, `created_at`, `updated_at` | 一本书/一个故事 |
| `voices` | `id TEXT PK`, `display_name`, `backend`, `backend_voice_id`, `language`, `gender`, `age_band`, `tags_json`, `ref_audio_path`, `ref_text`, `license`, `enabled`, `created_at` | 音色库条目；`id` 即复合标识 |
| `characters` | `id TEXT PK`, `project_id FK`, `canonical_name`, `profile_json`, `confidence REAL`, `evidence_count INT`, `voice_id FK NULL`, `locked INT`, `version INT`, `locked_at`, `created_at`, `updated_at` | 角色档案与绑定状态 |
| `aliases` | `id INTEGER PK`, `character_id FK`, `alias TEXT`, `confidence REAL`, `UNIQUE(character_id, alias)` | 角色别名与指代 |
| `utterances` | `id TEXT PK`, `project_id FK`, `chapter`, `seq`, `text`, `kind`, `character_id FK NULL`, `voice_id`, `audio_hash`, `created_at` | 已分段语句与生成记录 |
| `audio_cache` | `cache_key TEXT PK`, `path`, `backend`, `voice_id`, `size_bytes`, `hits`, `created_at`, `last_accessed` | 磁盘缓存元数据 |

索引：`characters(project_id, canonical_name)`、`aliases(alias)`、`utterances(project_id, chapter, seq)`、`audio_cache(last_accessed)`。

约束：
- `locked=1` 时 `voice_id` 非空。
- 自动流程禁止更新 `locked=1` 行的 `voice_id` / `version` / `locked_at`。
- 手动 revoice 写入新 `version`，旧绑定进 `voice_assignments` 历史表（Phase 1 可先用日志表）。

## 3. 核心接口

```python
class TTSBackend(ABC):
    backend_id: str

    def voices(self) -> list[VoiceInfo]: ...
    def synthesize(
        self,
        text: str,
        voice_id: str,
        language: str | None = None,
        speed: float = 1.0,
        seed: int | None = None,
        **kwargs,
    ) -> tuple[np.ndarray, int]: ...   # (waveform, sample_rate)
```

```python
class TextSegmenter:
    def segment(self, text: str, window: list[str] | None = None) -> list[Utterance]: ...

class CharacterResolver:
    def resolve(self, utterance: Utterance, project_id: str) -> CharacterDraft: ...

class VoiceAllocator:
    def allocate(self, profile: dict, candidates: list[VoiceInfo]) -> Allocation: ...

class AudioCache:
    def get(self, key: str) -> Path | None: ...
    def put(self, key: str, audio: np.ndarray, sr: int) -> Path: ...

class GatewayService:
    def synthesize(self, req: SpeechRequest) -> bytes | Iterator[bytes]: ...
```

## 4. 关键算法

### 4.1 文本分段

1. 按中文标点断句：`。！？；…` 与换行。
2. 对白判定：引号 `“ ” 「 」 『 』` 包裹，或句子含 `说道/问道/答道/喊道/笑道/低声道` 等提示词。
3. 对白行提取说话人提示：引号前最近的人名/称谓；无提示则回退到当前角色或旁白。
4. 单块目标 100–200 字，只在句末切开；块尾加 20ms 淡出防咔哒声。

### 4.2 角色置信度

```
confidence = 0.45 * alias_hits_norm
           + 0.30 * explicit_tag_hits_norm
           + 0.15 * attribute_agreement
           + 0.10 * recency_factor
```

- `alias_hits_norm`：别名/称谓命中次数归一到 0–1。
- `explicit_tag_hits_norm`：`"XX说"` 这类显式说话人标签。
- `attribute_agreement`：新证据与已有档案的年龄/性别/身份一致程度。
- `recency_factor`：最近 N 段内的出现密度。
- `evidence_count` 每次有效提及 +1；低于阈值只更新档案。

### 4.3 音色分配评分

硬过滤：语言匹配、部署形态允许该许可证、音色 `enabled=1`。

```
score = 0.35 * personality_match
      + 0.25 * age_band_match
      + 0.20 * role_match
      + 0.10 * unused_bonus
      + 0.10 * quality_prior
```

取最高分且未锁定给其他角色；平局用 `voice_id` 字典序保证确定性。旁白始终用 `narrator_default`，不参与打分。

### 4.4 锁定状态机

```
provisional --(confidence>=0.85 && evidence>=3)--> confirmed
confirmed  --(用户点击确认)--> locked
locked     --(用户显式 revoice)--> locked(version+1)
```

- 自动流程只能推进到 `confirmed`，不能直接改 `locked` 行。
- 故事内年龄/身份变化只更新 `profile_json`，不触发状态回退。
- revoice 后旧版本保留，缓存键因 `version` 变化而失效。

### 4.5 缓存与流式

```
cache_key = sha256(f"{text}|{voice_id}|{speed}|{seed}|{version}|{backend_version}")
```

- 命中直接返回 WAV；未命中调用 backend 并写入 LRU。
- 流式响应逐句生成；每句 20ms 淡出；最后一块带完整尾音。
- 预合成队列：播放第 N 句时，异步生成 N+1…N+3。

## 5. API 设计

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/api/health` | 服务状态、backend 加载状态、缓存统计 |
| POST | `/api/tts` | Legado HTTP TTS：`text`、`speakSpeed` → `audio/wav` |
| POST | `/v1/audio/speech` | OpenAI 兼容：`model`、`voice`、`input`、`speed`、`response_format` |
| GET | `/v1/voices` | 音色目录（可按 `language` 过滤） |
| GET | `/api/characters` | 角色档案列表 |
| POST | `/api/characters/{id}/confirm` | 确认并锁定音色 |
| POST | `/api/characters/{id}/revoice` | 显式换音色，生成新版本 |
| POST | `/api/prefetch` | 内部：推送预读文本 |
| GET | `/api/cache/stats` | 缓存命中率、条目数 |

Legado 规则示例：

```json
{
  "url": "http://127.0.0.1:8787/api/tts?text={{encodeURIComponent(speakText)}}&speed={{speakSpeed}}",
  "method": "GET",
  "contentType": "audio/wav"
}
```

OpenAI 兼容请求：

```bash
curl http://127.0.0.1:8787/v1/audio/speech \
  -H 'Content-Type: application/json' \
  -d '{"model":"kitten-mini","voice":"Eleanor","input":"Hello there.","speed":1.0}' \
  -o out.wav
```

## 6. 配置设计

`configs/config.yaml` 样例：

```yaml
server:
  host: 127.0.0.1
  port: 8787
database:
  url: sqlite:///data/aimultitts.db
cache:
  dir: data/cache
  max_size_mb: 2048
prefetch:
  chunk_chars: 160
  ahead_count: 3
narrator:
  voice_id: narrator_default
backends:
  kitten_mini:
    enabled: true
    model_path: ./kitten-tts-2-mini
    weights: int8
  ming:
    enabled: false
    model_path: ./models/Ming-3.0-tts-0.5b
cloud:
  allow_cloud: false
  backend: zonos3
```

所有字段可用 `AIMTTS_SERVER_PORT` 等环境变量覆盖。

## 7. 错误与日志

统一错误体：

```json
{"error": {"code": "VOICE_LOCKED", "message": "角色音色已锁定，请显式 revoice", "param": "voice_id"}}
```

状态码：`400` 参数错误、`403` 授权/锁定冲突、`404` 资源不存在、`501` backend 未实现、`503` 模型不可用。

日志要求：每个请求带 `request_id`；记录 `voice_id`、`cache_hit`、`backend`、`elapsed_ms`；不记录完整正文，只记录文本哈希。
