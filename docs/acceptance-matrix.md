# 验收矩阵

这张表是 CI、人工评审和 LoopForge / Grape Agent 的共同验收依据。改动涉及哪一行，就在 PR 里给出对应证据。

| ID | 验收点 | 自动检查 | 通过标准 |
|---|---|---|---|
| A1 | 旁白链路可合成 | `python -m pytest -q`（`tests/test_gateway.py`） | 未指定角色时使用 `narrator_default`，返回 WAV |
| A2 | 锁定角色音色不可被自动改 | `python -m pytest -q`（`tests/test_registry.py`） | `locked=1` 时 `auto_assign` 抛错，音色不变 |
| A3 | 换音色版本化 | `python -m pytest -q`（`tests/test_registry.py`） | `revoice` 成功且 `version` 递增，旧版本可追溯 |
| A4 | 别名与档案累积 | `python -m pytest -q`（`tests/test_registry.py`） | 新证据增加 `evidence_count`，不改已锁定音色 |
| A5 | 中文分段与说话人提示 | `python -m pytest -q`（`tests/test_segmenter.py`） | 引号/说话动词正确切分，`speaker_hint` 非空 |
| A6 | API 契约 | `python -m pytest -q`（`tests/test_api.py`） | health / voices / characters / segment 端点可用 |
| A7 | 代码质量 | `python -m ruff check .` | 零错误 |
| A8 | 前端类型与构建 | `npm --prefix web run build` | vue-tsc 无错误，生产构建成功 |
| A9 | 部署描述有效 | `docker compose config -q` | compose 配置解析通过 |
| A10 | 镜像可构建 | `docker build -f Dockerfile -t aimultitts-backend:ci .` 及 web 镜像 | 两个镜像均构建成功（默认不含 kittenml，见 `docs/05-devops.md`） |
| A11 | PR 治理 | CI `pr-governance` 作业 | PR 标题符合规范并带 Jira key（或 `[skip-jira]`） |
| A12 | 真实模型出声（需 `kittenml` + 模型目录） | 手动：启动服务后调用 `/v1/audio/speech` | 返回可播放 WAV，无 503 |

CI 自动覆盖 A1–A11；A12 需要本地安装 `kittenml>=0.2` 与 `onnxruntime>=1.20` 并同步音色后人工验证。
