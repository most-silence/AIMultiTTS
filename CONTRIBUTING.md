# 贡献与交付规范

所有人类和 AI Agent 的改动都走同一套约定，目的是让 Jira、Git、CI 与验收记录能互相对上。

## 1. 分支与命名

- 默认分支：`main`，不接受直接提交，只接受 PR。
- 分支名：`<type>/AIMTTS-<issue>-<slug>`，例如 `feat/AIMTTS-12-voice-scoring`。
- 允许 type：`feat | fix | refactor | docs | chore | test | perf | build | ci`。
- 没有 Jira 单的杂务使用 `chore/skip-jira-<slug>`，并在 PR 标题加 `[skip-jira]`。

## 2. 提交与 PR 标题

- 提交信息：`<type>(AIMTTS-<n>): <简短说明>`。
- PR 标题：同样的格式，CI 的 `pr-governance` 作业会校验；无 Jira 单用 `[skip-jira]` 豁免。
- Jira Smart Commits（写在提交正文）：`AIMTTS-123 #comment 已完成音色锁定状态机`、`AIMTTS-123 #time 2h`。

## 3. 提 PR 之前

```bash
bash scripts/check.sh            # ruff + pytest + 前端构建，与 CI 一致
docker compose config -q         # 改过部署配置时执行
```

可选安装本地 pre-commit 门禁（只跑后端快速检查）：

```bash
git config core.hooksPath .githooks
chmod +x .githooks/pre-commit
```

## 4. 硬约束

1. `locked=1` 角色的 `voice_id` 不允许被自动流程修改；换音色必须走显式 `revoice` 并生成新版本。
2. 身份层（`src/aimultitts/services/registry.py`）的任何行为变更必须补测试。
3. 不允许为可用性临时换音色；跨端模型漂移时只能失败或等待。
4. 不提交模型权重、`data/`、配置密钥或任何凭据。
5. 验收以 [`docs/acceptance-matrix.md`](docs/acceptance-matrix.md) 为准，逐项勾选后再请求评审。

## 5. 评审

- PR 描述必须包含 Jira 链接、改动摘要、测试结果和验收矩阵结论。
- 至少一人审批；涉及身份层或授权的改动需要额外人工复核。
- CI 全绿（backend 3.11/3.13、frontend、docker、pr-governance）才可合并。
