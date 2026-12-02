# 04 开发指南

## 1. 环境准备

- Windows 10/11 或 Linux
- Python 3.11–3.13（推荐 3.11；本机 3.13 已验证可安装核心依赖）
- Git + Git LFS（克隆 KittenTTS Mini 仓库时需要）
- 可选：CUDA 12.x + PyTorch（GPU backend）

```bash
# 检查
python --version
git --version
git lfs version
```

## 2. 初始化

```bash
cd E:/AIProjetct/AIMultiTTS
uv venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
uv pip install -e ".[kitten,dev]"
cp configs/config.example.yaml configs/config.yaml
```

`kitten-tts-2-mini` 已克隆在项目根目录；若重新克隆：

```bash
git clone https://huggingface.co/KittenML/kitten-tts-2-mini
```

克隆时 Git LFS 可能提示 `g2p/cmu_misaki_us.json` 应为指针但不是——这是上游 `.gitattributes` 误配，文件本身是完整 JSON，可忽略。

## 3. 启动与验证

```bash
uvicorn aimultitts.main:app --reload --host 127.0.0.1 --port 8787
```

```bash
curl http://127.0.0.1:8787/api/health
curl http://127.0.0.1:8787/v1/voices
curl http://127.0.0.1:8787/v1/audio/speech \
  -H 'Content-Type: application/json' \
  -d '{"model":"kitten-mini","voice":"Eleanor","input":"Hello there.","speed":1.0}' \
  -o out.wav
```

第一次合成会加载 KittenTTS Mini 的 ONNX 图，需等待数秒。

## 4. 阅读 App 接入（Legado / 阅读 3.0）

在"朗读设置 → 语音引擎 → 在线朗读 → 添加"里导入：

```json
{
  "url": "http://127.0.0.1:8787/api/tts?text={{encodeURIComponent(speakText)}}&speed={{speakSpeed}}",
  "method": "GET",
  "contentType": "audio/wav"
}
```

云端部署时把 `127.0.0.1:8787` 换成域名，并开启 HTTPS 与鉴权。建议同时开启：

- 流式播放音频
- 预合成并发（默认 8）——这是本项目预读窗口的来源

## 5. 开发流程

```bash
# 格式化与 lint
ruff check .
ruff format .

# 测试
pytest -q
```

分支约定：`main` 稳定，`feat/xxx` 功能分支，`docs/xxx` 文档分支。提交前保证 `ruff check` 与 `pytest` 通过。

## 6. 新增一个 TTS Backend

1. 在 `src/aimultitts/backends/` 新建模块，继承 `TTSBackend`。
2. 实现 `backend_id`、`voices()`、`synthesize()`；`synthesize` 返回 `(waveform: np.ndarray, sample_rate: int)`。
3. 在 `main.py` 的 `build_backends()` 中按配置实例化并注册。
4. 在 `configs/config.example.yaml` 增加对应配置段。
5. 在音色库（`voices` 表）写入该 backend 的音色条目，`id` 格式为 `{backend_id}:{voice_name}`。
6. 补一个 backend 单测，验证输出形状与采样率。

注意：`voice_id` 必须包含 `model_id`，否则同一角色跨模型会变声。

## 7. 新增音色

- 固定音色（如 KittenTTS Mini）：直接读 `available_voices`，写入 `voices` 表。
- 克隆音色：准备 5–30 秒干净参考音频 + 准确转写，存到 `data/voices/`，写入 `voices.ref_audio_path` 与 `ref_text`。
- 每个音色必须标注 `license` 和 `enabled`；云端部署前检查授权。

## 8. 角色音色锁定调试

- 查看角色档案：`GET /api/characters?project_id=xxx`
- 手动确认：`POST /api/characters/{id}/confirm`
- 显式换音色：`POST /api/characters/{id}/revoice`
- 验证：修改文本里的年龄描述后朗读，音色应保持不变；缓存键因 `version` 变化而失效。

## 9. 部署

```bash
# 本地容器
docker build -t aimultitts:0.1 .
docker run --rm -p 8787:8787 \
  -v "$PWD/kitten-tts-2-mini:/app/kitten-tts-2-mini" \
  -v "$PWD/data:/app/data" \
  aimultitts:0.1
```

云端：镜像 + 模型权重卷 + PostgreSQL；`cloud.allow_cloud=true` 时才允许云端路由。Fish Drama 3 / S2 Pro 不进入默认云端 backend。

## 10. 前端管理台开发

前端位于 `web/`，技术栈 Vue 3 + Vite + TypeScript，风格为音频工作台。

```bash
cd web
npm install
npm run dev          # http://127.0.0.1:5173
npm run typecheck
npm run build
```

Vite 开发服务器把 `/api` 与 `/v1` 代理到 `http://127.0.0.1:8787`，所以先启动后端网关再开前端。页面包括角色音色绑定、音色库同步与试听、预读分段分析、服务状态。

## 11. 常见问题

| 问题 | 原因 | 处理 |
|---|---|---|
| 中文朗读无声/乱码 | KittenTTS Mini 无中文 | 接入 Ming / IndexTTS backend |
| 角色音色突然变了 | `voice_id` 未绑定 model_id 或版本被重置 | 检查 `voice_id` 复合键与 `version` |
| 阅读 App 拿不到预读窗口 | 未开启预合成并发 | 开启 Legado `ttsPreSynthesisConcurrency` |
| 缓存不命中 | `seed`/`speed`/`version` 不一致 | 统一参数规范化后再算 hash |
| 云端合规风险 | 音色授权未标注 | 启动前审计 `voices.license` |

## 11. 里程碑

| 阶段 | 目标 | 状态 |
|---|---|---|
| Phase 0 | 技术栈、需求、架构、详细设计、脚手架 | 已完成 |
| Phase 1 | KittenTTS Mini 旁白 + 音色库 + 手动角色绑定锁定 | 已完成（核心） |
| Phase 1 | 前端管理台骨架（Vue 3 + Vite + TS，音频工作台） | 已完成 |
| Phase 1 | DevOps：GitHub Actions CI + Docker 部署 + 本地门禁 + 验收矩阵 | 已完成（Jira/Grape/LoopForge 待接入） |
| Phase 2 | 中文克隆 backend + 自动分段/角色识别 + 预合成 | 待开始 |
| Phase 3 | 云端路由 + Android TTS 引擎 + 管理界面 | 待开始 |
| Phase 4 | 质量评测、授权审计、性能优化 | 待开始 |
