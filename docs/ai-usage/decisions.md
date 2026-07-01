# AI 建议与关键决策

本文档记录 AI 给出的重要建议、开发者是否采纳，以及关键工程决策的原因。

## 已采纳的建议

| 建议 | 是否采纳 | 原因 |
| --- | --- | --- |
| 第一版聚焦 MVP | 已采纳 | 作业重点是工程判断和取舍，不是堆满平台能力。 |
| 采用至少一次投递语义 | 已采纳 | 外部 HTTP 调用无法普遍保证恰好一次，至少一次更符合现实。 |
| 将作业要求整理为独立文档 | 已采纳 | 方便后续 AI 和人工都能先读原始要求。 |
| 增加演进方案 | 已采纳 | 能体现第一版取舍和未来增长路径。 |
| 使用 FastAPI、SQLAlchemy、SQLite、httpx、pytest | 已采纳 | 适合快速实现 MVP，并能清楚展示可靠投递核心机制。 |
| 增加 ruff、mypy、pre-commit、import-linter | 已采纳 | 能保护代码质量、类型边界和 Clean Architecture 依赖方向。 |
| 使用 uv 管理 Python 和依赖 | 已采纳 | 开发者明确要求，且 uv 能提供稳定的依赖同步和锁定体验。 |
| 将 AI 使用说明拆成目录 | 已采纳 | 便于长期维护总览、协作过程和决策记录。 |
| Phase 1 先使用 in-memory repository | 已采纳 | 先完成 API 与 use case 的垂直切片，SQLite 持久化放到后续阶段，避免一次性实现过多。 |
| 测试目录按 DDD 业务领域组织 | 已采纳 | 测试关注业务能力保护，不需要复刻 Clean Architecture 分层；unit 和 integration 都按业务域划分。 |
| MVP 使用 SQLAlchemy metadata 管理表 | 已采纳 | 表结构少且处于 MVP 阶段，`create_all` 足够；Alembic 放到生产化演进。 |
| Phase 4+5 合并开发投递闭环 | 已采纳 | 已具备提交 API、状态查询和持久化后，可以一次性补齐投递、重试和 worker tick，形成完整 MVP 闭环。 |

## 暂不采纳或后置的建议

| 建议 | 是否采纳 | 原因 |
| --- | --- | --- |
| 第一版引入 Kafka 或完整消息队列 | 暂不采纳 | MVP 通知量较小，进程内 worker 更简单；队列作为后续演进。 |
| 第一版拆成微服务 | 暂不采纳 | 当前需求边界小，单体服务更利于交付和测试。 |
| 第一版做可视化管理后台 | 暂不采纳 | 作业重点是可靠投递机制，状态查询 API 和日志已能满足 MVP。 |
| 第一版做复杂供应商配置平台 | 暂不采纳 | 初版允许调用方直接提交 URL、headers、body，后续再演进 provider 配置。 |
| 第一版做多区域灾备 | 暂不采纳 | 成本和复杂度过高，不符合 MVP 目标。 |
| 声称恰好一次投递 | 不采纳 | 外部供应商不一定支持幂等或事务确认，承诺恰好一次不真实。 |
| 第一版强制 Docker 和 CI | 暂不采纳 | 先保证本地运行、测试和质量门完整；CI 后续可补。 |
| Phase 3 引入 Alembic | 暂不采纳 | 当前只需验证 SQLite 持久化闭环，迁移体系后置到生产化阶段。 |
| MVP retry jitter | 暂不采纳 | 当前使用固定退避保证测试确定性；jitter 放到多 worker 或高并发重试阶段。 |

## 开发者确认的关键决策

- 仓库名和当前文件夹名一致，均为 `rc_nature`。
- 架构采用 DDD 与 Clean Architecture 混合方式。
- AI 开发流程必须遵循“需求 -> spec -> 确认 -> plan -> TDD 实现”。
- 开发过程严格遵守 TDD。
- 测试必须纳入 pre-commit。
- AI 每次修改代码后必须运行 `uv run pre-commit run --all-files`。
- 使用 uv 管理 Python、虚拟环境和依赖。
- 依赖版本通过 `pyproject.toml` 精确版本和 `uv.lock` 锁定。
- mypy 纳入必选代码质量工具。
- import-linter 用于检查 Clean Architecture 依赖方向。
- `POST /notifications` 第一版只创建任务，不执行外部 HTTP 投递。
- Phase 1 不宣称已满足可靠持久化，可靠性闭环需要后续 SQLite、worker 和重试阶段补齐。
- 测试组织采用 DDD 口径，例如 `tests/unit/notification/` 和 `tests/integration/notification/`。
- `GET /notifications/{task_id}` 第一版先查询 in-memory 任务状态；Phase 3 后查询 SQLite 持久化任务，`last_error` 和 `next_attempt_at` 先保留为可空字段。
- Phase 3 起默认 repository 切换为 SQLite + SQLAlchemy。
- 数据库表通过 SQLAlchemy `Base.metadata.create_all(engine)` 初始化。
- Phase 4+5 后支持 `httpx` 外部投递、可重试失败判定、投递 attempt 记录和可选进程内 worker。
- 自动 worker 默认关闭，通过 `DELIVERY_WORKER_ENABLED=true` 开启。

## 后续需要继续记录的内容

- 每个业务功能实现时，AI 是否提出了替代方案。
- 哪些 AI 建议被人工修改、重写或拒绝。
- 最终 API 契约、重试策略、失败归档策略的实现细节和取舍原因。
