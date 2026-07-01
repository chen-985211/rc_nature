# 开发者工程决策与取舍

本文档记录开发者在本项目中确认的关键工程决策、取舍原因和后续边界。AI 负责辅助整理上下文、生成候选实现、执行测试和同步文档，但最终范围与取舍由开发者确认。

## 已确认的工程决策

| 决策 | 原因 |
| --- | --- |
| 第一版聚焦 MVP | 作业重点是工程判断和取舍，不是堆满平台能力。 |
| 采用至少一次投递语义 | 外部 HTTP 调用无法普遍保证恰好一次，至少一次更符合现实。 |
| 将作业要求整理为独立文档 | 方便后续 AI 和人工都能先读原始要求。 |
| 增加演进方案 | 体现第一版取舍和未来增长路径。 |
| 使用 FastAPI、SQLAlchemy、SQLite、httpx、pytest | 适合快速实现 MVP，并能清楚展示可靠投递核心机制。 |
| 增加 ruff、mypy、pre-commit、import-linter | 保护代码质量、类型边界和 Clean Architecture 依赖方向。 |
| 使用 uv 管理 Python 和依赖 | 开发者明确要求，且 uv 能提供稳定的依赖同步和锁定体验。 |
| 将 AI 使用说明拆成目录 | 便于长期维护总览、协作过程和决策记录。 |
| Phase 1 先使用 in-memory repository | 先完成 API 与 use case 的垂直切片，SQLite 持久化放到后续阶段，避免一次性实现过多。 |
| 测试目录按 DDD 业务领域组织 | 测试关注业务能力保护，不需要复刻 Clean Architecture 分层；unit 和 integration 都按业务域划分。 |
| MVP 使用 SQLAlchemy metadata 管理表 | 表结构少且处于 MVP 阶段，`create_all` 足够；Alembic 放到生产化演进。 |
| Phase 4+5 合并开发投递闭环 | 已具备提交 API、状态查询和持久化后，可以一次性补齐投递、重试和 worker tick，形成完整 MVP 闭环。 |
| Phase 7 一次性补齐排障与人工补偿能力 | 投递尝试查询、dead letter 查询、手动重试、结构化日志、CI 和 API 示例能提升作业完整度，同时不引入重基础设施。 |

## 后置到生产化阶段的事项

| 事项 | 原因 | 后续方向 |
| --- | --- | --- |
| Kafka、RabbitMQ、Celery 等完整消息队列 | MVP 通知量假设较小，进程内 worker 更简单。 | 流量增长或多实例部署时引入。 |
| 微服务拆分 | 当前需求边界小，单体服务更利于交付和测试。 | 当通知平台被多个团队独立演进时再拆分。 |
| 可视化管理后台 | 作业重点是可靠投递机制，当前 API 已支持排障和人工补偿。 | 后续为运营人员提供 UI。 |
| 复杂供应商配置平台 | 初版允许调用方直接提交 URL、headers、body。 | 后续增加 provider 配置、签名、限流、熔断和优先级。 |
| 多区域灾备 | 成本和复杂度过高，不符合 MVP 目标。 | 进入生产 SLO 设计阶段再评估。 |
| 恰好一次投递承诺 | 外部供应商不一定支持幂等或事务确认，承诺恰好一次不真实。 | 通过业务事件 ID 和供应商幂等降低重复投递影响。 |
| Phase 3 引入 Alembic | 当前只需验证 SQLite 持久化闭环，迁移体系会增加交付复杂度。 | 多环境部署或表结构频繁变更时引入。 |
| retry jitter | 固定退避便于测试确定性，当前没有高并发重试压力。 | 多 worker 或高并发阶段加入 jitter。 |
| 完整 metrics/tracing | 当前结构化日志已能支撑审阅和基础排障。 | 生产化阶段接入 Prometheus/OpenTelemetry。 |

## 开发者确认的关键规则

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
- 测试组织采用 DDD 口径，例如 `tests/unit/notification/` 和 `tests/integration/notification/`。
- Phase 3 起默认 repository 切换为 SQLite + SQLAlchemy。
- 数据库表通过 SQLAlchemy `Base.metadata.create_all(engine)` 初始化。
- 自动 worker 默认关闭，通过 `DELIVERY_WORKER_ENABLED=true` 开启。
- 手动重试仅允许 `failed` 和 `dead_letter` 任务回到 `retrying`，历史投递尝试、`attempt_count` 和原始 `last_error` 保留。
- `max_attempts` 表示自动投递上限；人工重试属于显式补偿动作，后续总尝试次数可以超过 `max_attempts`。

## Phase 7 决策记录

背景：

- MVP 已经具备可靠投递闭环，但审阅失败任务时如果只有状态查询，排障信息不够直接。
- `delivery_attempts` 已落库，适合补一个轻量查询接口把已有能力暴露出来。
- 作业更看重工程判断，适合增加可观测性和人工补偿能力，而不是直接上队列、PostgreSQL 或管理后台。

开发者决策：

- 增加 `GET /notifications/{task_id}/attempts`，用于查看每次投递尝试。
- 增加 `GET /notifications/dead-letter`，用于查看近期失败归档任务。
- 增加 `POST /notifications/{task_id}/retry`，用于对失败任务执行人工补偿。
- 增加结构化日志，覆盖提交、投递结果、人工重试和 worker 异常。
- 增加 GitHub Actions CI，复用本地 pre-commit 质量门。
- 增加 `docs/api-examples.md`，让本地演示和审阅路径更清楚。

取舍：

- 当前不做分页游标，只保留 `limit`，因为 MVP 数据量假设较小。
- 当前不做管理后台，避免把展示层复杂度引入作业核心。
- 当前不引入 PostgreSQL、Alembic、队列和分布式锁，保留为生产化阶段。
- 当前不实现完整 metrics/tracing，先用稳定事件名的结构化日志满足基础排障。

体现的工程能力：

- 用 API 暴露已有数据，而不是引入新平台能力。
- 在失败补偿上给出明确状态边界，只允许终态失败任务人工重试。
- 让本地质量门和 CI 使用同一条命令，降低环境差异。
- 保持 MVP 可运行、可测试、可解释，同时为生产化演进留下路径。
