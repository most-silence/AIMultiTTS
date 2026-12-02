# 给编码 Agent 的项目说明

LoopForge / Grape / 本地编码助手接手本仓库任务时，先读这里，再开工。

## 必读顺序

1. `README.md`：项目定位与当前阶段。
2. `docs/02-architecture.md`：四层架构与 ADR。
3. `docs/03-detailed-design.md`：数据表、接口、算法与缓存键。
4. `docs/acceptance-matrix.md`：验收项与自动检查命令。
5. 与本任务相关的源码和测试。

## 不可违反的约束

- **音色身份不可变**：`locked=1` 的角色，`voice_id` 永久不变；自动分配、重新识别、预读更新都不能改。显式换音色只能调用 `revoice`，并保留版本历史。
- **不临时换音色**：云端不可用时失败或等待，不允许 fallback 到别的音色。
- **voice_id 是复合身份**：必须包含模型、参考音频/embedding、seed 与采样参数，不能简化成一个名字。
- **旁白默认固定**：`narrator_default`。
- **不写凭据**：Jira / Grape / LoopForge / 模型 API 的 token 只走环境变量，不写入仓库文件。
- **不改门禁**：不能为了让 CI 通过而删除或修改测试、ruff 配置、CI 作业。

## 工作流

1. 按 Jira 单（或任务描述）确认验收项，映射到 `docs/acceptance-matrix.md` 的编号。
2. 在短生命周期分支上实现，优先补测试而不是补注释。
3. 跑 `bash scripts/check.sh`；改过部署配置再跑 `docker compose config -q`。
4. 自查硬约束，尤其是锁定状态机相关代码。
5. 提交信息用 `<type>(AIMTTS-<n>): ...`，PR 标题同格式，描述里逐条列出验收结论。

## 完成的定义

- `docs/acceptance-matrix.md` 中受影响的检查项全部通过。
- CI 全绿，人工审批通过。
- 没有遗留 TODO 掩盖功能缺口；未完成的部分在 PR 中明确列出。
