# AI 协作过程

本文档按阶段记录 AI 在项目中的参与过程。

## 2026-07-01：作业说明解析

AI 读取并解析了 `AI Coding 作业_11280.pdf`，确认该文件是一份 API 通知系统设计与实现作业说明。

AI 提取出的核心要求：

- 通过 GitHub 仓库提交，仓库名为 `rc_{your_nickname}`。
- 仓库需要包含 README 或设计文档、MVP 代码实现、AI 使用说明。
- 作业重点关注工程判断、系统边界、可靠性处理、AI 输出取舍能力。

## 2026-07-01：项目文档初始化

AI 根据作业说明初始化了项目文档：

- `README.md`
- `AGENTS.md`
- `docs/assignment-requirements.md`
- `docs/mvp-plan.md`
- `docs/evolution-plan.md`
- `docs/ai-usage/README.md`

开发者确认仓库名和当前文件夹名一致，均为 `rc_nature`。

## 2026-07-01：架构与开发流程约束

开发者要求项目采用 DDD 与 Clean Architecture 混合架构。AI 据此补充了：

- 架构目标。
- 分层职责。
- 依赖方向。
- 建议目录结构。
- 领域模型候选。
- 状态流转和请求生命周期。

开发者还要求 AI 开发过程必须遵守：

- 先等开发者提出需求。
- AI 先给出 spec。
- 开发者确认 spec 后，AI 再给 plan。
- 最后根据 plan 生成代码。

AI 将该流程写入 `docs/development-process.md` 和 `AGENTS.md`。

## 2026-07-01：TDD 与质量门

开发者要求开发过程严格遵守 TDD。AI 补充了完整测试规范：

- `docs/testing/TESTING_STRATEGY.md`
- `docs/testing/TESTING_MATRIX.md`
- `docs/testing/TESTING_LAYOUT.md`
- `docs/testing/TESTING_REQUIREMENTS.md`
- `docs/testing/TESTING_RUNBOOK.md`

随后开发者要求测试纳入 pre-commit，并要求 AI 每次改完代码运行 pre-commit 验证。AI 将该要求写入 `AGENTS.md`、开发流程文档和测试运行手册。

## 2026-07-01：项目骨架搭建

AI 按照 TDD 搭建 Python 项目骨架：

1. 先编写 import smoke test。
2. 运行测试，确认因 `notification_service` 包不存在而失败。
3. 创建最小包结构。
4. 重新运行测试，确认通过。

项目骨架包括：

- `pyproject.toml`
- `.python-version`
- `.pre-commit-config.yaml`
- `uv.lock`
- `src/notification_service/`
- `tests/unit/test_package_import.py`

开发者补充要求使用 uv 管理 Python 和依赖，并进行版本锁定。AI 将项目切换为 uv 工作流，并通过 `uv.lock` 锁定完整依赖树。

验证结果：

- `uv run pytest` 通过。
- `uv run pre-commit run --all-files` 通过。

## 2026-07-01：AI 使用说明目录化

开发者提出将单文件 `docs/ai-usage.md` 调整为目录结构。AI 将其拆分为：

- `docs/ai-usage/README.md`
- `docs/ai-usage/sessions.md`
- `docs/ai-usage/decisions.md`

拆分原因：

- 总览、过程记录和决策记录职责不同。
- 后续实现阶段会持续追加 AI 协作记录，目录结构更容易维护。

## 2026-07-01：项目进度文档

开发者要求新增 `process.md`，记录当前仓库已经完成的任务和未来规划任务。

AI 新增 [项目进度与规划](../process.md)，内容包括：

- 当前仓库状态。
- 已完成任务。
- 已完成提交。
- 后续业务 MVP 开发阶段规划。
- 暂不做事项。
- 每阶段完成标准。

## 2026-07-01：Phase 1 提交通知任务 API

开发者确认开始 PDF 需求中的 MVP 开发。AI 先给出 `POST /notifications` 的 spec，再给出 plan，开发者确认后开始实现。

AI 按 TDD 执行：

1. 编写 `notification` 业务域下的 unit 和 integration 失败测试。
2. 运行测试，确认失败原因是目标模块尚不存在。
3. 实现最小 domain 模型、application use case、in-memory repository、id generator 和 FastAPI route。
4. 重新运行测试，确认功能测试通过。

本阶段实现内容：

- `NotificationTask`、`TargetRequest`、`TaskStatus`。
- `SubmitNotificationCommand`、`SubmitNotificationResult`、`SubmitNotificationUseCase`。
- `NotificationTaskRepository` 和 `IdGenerator` ports。
- `InMemoryNotificationTaskRepository`。
- `StaticIdGenerator`、`SequentialIdGenerator`、`UuidIdGenerator`。
- `POST /notifications`。
- `X-Internal-Token` 鉴权。
- 请求字段校验。

本阶段保留的限制：

- 该阶段暂未实现 SQLite 持久化，后续 Phase 3 已补齐。
- 尚未实现状态查询 API。
- 该阶段暂未实现 worker，后续 Phase 4+5 已补齐。
- 该阶段暂未实现外部 HTTP 投递、重试和 dead letter，后续 Phase 4+5 已补齐。

开发者随后明确：测试不需要遵循 Clean Architecture 的分层组织，但需要遵循 DDD，按业务领域划分 unit 和 integration 测试。AI 据此将测试目录调整为：

- `tests/unit/notification/`
- `tests/integration/notification/`

## 2026-07-01：Phase 2 任务状态查询 API

开发者确认继续开发任务状态查询 API。AI 先给出 `GET /notifications/{task_id}` 的 spec，再给出 plan，开发者确认后开始实现。

AI 按 TDD 执行：

1. 编写 `notification` 业务域下的 unit 和 integration 失败测试。
2. 运行测试，确认失败原因是 `GetNotificationStatusUseCase` 尚不存在。
3. 扩展 `NotificationTask`，增加 `last_error` 和 `next_attempt_at`。
4. 增加 `GetNotificationStatusResult` 和 `GetNotificationStatusUseCase`。
5. 增加 `GET /notifications/{task_id}`。
6. 重新运行测试，确认功能测试通过。

本阶段实现内容：

- 根据 task id 查询任务状态。
- 查询不存在任务返回 `404 Not Found`。
- 查询接口复用 `X-Internal-Token` 鉴权。
- 查询响应包含 `attempt_count`、`max_attempts`、`last_error`、`next_attempt_at`。

本阶段保留的限制：

- 仍使用 in-memory repository。
- `last_error` 和 `next_attempt_at` 暂时为 `null`。
- 该阶段暂未实现 SQLite 持久化、worker、外部 HTTP 投递和重试；SQLite 持久化后续 Phase 3 已补齐。

## 2026-07-01：Phase 3 SQLite 持久化

开发者询问数据库表如何管理。开发者确认 MVP 阶段使用 SQLAlchemy metadata：

- 使用 `Base.metadata.create_all(engine)` 初始化表结构。
- 不引入 Alembic。
- Alembic 放到生产化或多环境部署阶段再引入。

开发者确认后，AI 按 TDD 执行：

1. 编写 SQLite repository integration 失败测试。
2. 编写 app 重新创建后仍可查询任务的失败测试。
3. 增加 SQLAlchemy `Base`、engine、session factory 和 `init_database`。
4. 增加 `notification_tasks` 和 `delivery_attempts` ORM 表。
5. 增加 `SqlAlchemyNotificationTaskRepository`。
6. 将 `create_app` 默认 repository 从 in-memory 切换为 SQLite。
7. 运行测试确认通过。

本阶段实现内容：

- SQLite 持久化通知任务。
- 根据 task id 查询 SQLite 中的任务。
- 根据 idempotency key 查询已有任务。
- 使用同一个 SQLite 文件重建 app 后仍可查询任务。
- 预留 `delivery_attempts` 表。

本阶段保留的限制：

- 该阶段暂未实现 worker，后续 Phase 4+5 已补齐。
- 该阶段暂未实现外部 HTTP 投递，后续 Phase 4+5 已补齐。
- 该阶段暂未实现重试、dead letter 和投递尝试记录写入，后续 Phase 4+5 已补齐。

## 2026-07-01：Phase 4+5 自动投递与重试闭环

开发者提出后续开发范围可以更大，并确认将 Phase 4 外部 HTTP 投递与 Phase 5 进程内 worker 合并，目标是一次性完成通知投递闭环 MVP。

AI 先给出 spec：

- 增加外部 HTTP dispatcher port 和 `httpx` adapter。
- 增加单任务投递 use case。
- 增加成功、可重试失败、不可重试失败判定。
- 增加 retry policy 和 `next_attempt_at`。
- 增加 `delivery_attempts` 记录写入。
- 增加到期任务扫描能力。
- 增加可选进程内 worker。

开发者确认后，AI 给出 plan，并按 TDD 执行：

1. 编写投递 use case、retry policy、worker tick 和 SQLite repository 的失败测试。
2. 运行测试，确认失败原因是 `DispatchResult`、`DeliveryAttempt` 等生产代码尚不存在。
3. 增加 `DeliveryAttempt`、任务投递状态变化行为和 application ports。
4. 增加 `RetryPolicy` 与 `DeliverNotificationTaskUseCase`。
5. 扩展 SQLAlchemy repository，支持到期任务查询和投递尝试记录。
6. 增加 `HttpNotificationDispatcher`、`SystemClock` 和 `NotificationDeliveryWorker`。
7. 在 FastAPI 中增加可选后台 worker 生命周期，默认关闭。
8. 运行测试和 pre-commit 质量门。

本阶段实现内容：

- 提交任务后可由 worker 扫描并投递。
- HTTP 2xx 标记为 `succeeded`。
- 网络错误、timeout、HTTP 429、HTTP 5xx 进入 `retrying` 或达到最大次数后进入 `dead_letter`。
- 大多数 HTTP 4xx 标记为 `failed`。
- 每次投递写入 `delivery_attempts`。
- worker 支持 `DELIVERY_WORKER_ENABLED`、`DELIVERY_WORKER_INTERVAL_SECONDS`、`DELIVERY_WORKER_BATCH_SIZE`。

本阶段关键取舍：

- MVP 使用固定退避：1m、5m、15m、1h。
- jitter 暂不实现，后续多 worker 或高并发重试阶段再加入。
- 不引入 Kafka、Celery、RabbitMQ 或分布式锁。

本阶段提交：

- `828897e feat: add delivery worker`

后续 review 修复：

- 增加 `delivering` 投递租约，锁超时后任务重新进入 worker 扫描。
- 后台 worker loop 捕获单轮异常并继续下一轮。
- 文档明确当前 MVP 支持 JSON-compatible body，attempt 记录当前主要通过数据库或 repository 观测。
- 架构文档区分当前 MVP 事务边界与后续生产化 Unit of Work 方向。

## 2026-07-01：Phase 6 交付文档收尾

开发者确认进入交付收尾。AI 先给出 Phase 6 spec，再给出 plan，开发者确认后开始执行。

本阶段目标：

- 对照 PDF 作业要求检查最终交付物。
- 让 README 能独立说明问题理解、核心设计、MVP 能力、可靠性语义、边界取舍和演进方向。
- 新增交付验收清单。
- 更新 process 和 AI usage，记录当前完成状态。
- 不新增业务功能，不引入新基础设施。

AI 执行内容：

1. 复查 `docs/assignment-requirements.md` 和当前 README/process/AI usage。
2. 扩展 README，使其成为作业交付入口。
3. 新增 `docs/delivery-checklist.md`，逐项对照作业要求。
4. 更新 `docs/process.md`，记录 Phase 4+5 提交和 Phase 6 收尾。
5. 更新 AI usage 总览和协作过程。
6. 执行一致性关键词检查和最终质量门。

## 2026-07-01：Phase 7 可观测性与人工补偿增强

开发者希望一次性完成作业加分项，但保留开发者决策主导的记录方式。开发者确认范围后，AI 按 TDD 实现 Phase 7。

本阶段背景：

- MVP 已能提交、持久化、投递、重试和失败归档。
- 失败任务需要更直接的排障入口，而不只依赖数据库或代码层 repository。
- 人工补偿是可靠投递系统常见能力，但不必为此引入管理后台或队列基础设施。
- 远端 CI 可以证明本地质量门不是只在开发机器上可运行。

本阶段实现内容：

- `GET /notifications/{task_id}/attempts`：查询单个任务的投递尝试明细。
- `GET /notifications/dead-letter`：查询近期 dead letter 任务。
- `POST /notifications/{task_id}/retry`：对 `failed` 或 `dead_letter` 任务发起人工重试。
- 结构化日志：记录提交、投递结果、人工重试和 worker tick 异常。
- GitHub Actions CI：执行 uv 依赖同步和 pre-commit 质量门。
- `docs/api-examples.md`：补充本地启动、提交、查询、dead letter 和手动重试示例。

本阶段取舍：

- 不做管理后台，当前用 API 覆盖排障和人工补偿。
- 不做分页游标，dead letter 查询先提供 `limit`。
- 不引入 PostgreSQL、Alembic、队列或分布式锁，这些继续作为生产化演进项。
- 不实现完整 metrics/tracing，当前先通过稳定事件名的结构化日志满足基础排障。

本阶段状态：

- 代码和文档已实现。
- 待开发者审阅后再提交。
