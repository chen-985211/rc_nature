# 项目进度与规划

本文档记录当前仓库已经完成的任务、当前状态，以及后续开发规划。后续每完成一个阶段或调整优先级，都应更新本文档。

## 当前仓库状态

- 仓库名：`rc_nature`。
- 当前分支：`main`。
- 当前阶段：已完成提交通知任务 API、任务状态查询 API、投递尝试查询 API、dead letter 查询 API、手动重试 API、SQLite 持久化、外部 HTTP 投递、重试判定、stale delivering 恢复、结构化日志、GitHub Actions CI、可选进程内 worker 和交付文档收尾。Phase 7 当前实现已完成，待开发者审阅后提交。
- 当前限制：尚未实现分布式 worker 锁、队列化调度、管理后台、完整 metrics/tracing 和复杂供应商治理。
- 开发流程：需求 -> spec -> 开发者确认 -> plan -> TDD 实现。
- 质量门：每次代码修改后必须运行 `uv run pre-commit run --all-files`。

## 已完成任务

### 1. 作业要求解析

已从 PDF 作业说明中整理出：

- 作业背景和目标。
- 提交内容要求。
- 系统边界、可靠性与失败处理、取舍与演进要求。
- 评估重点。

对应文档：

- [作业要求整理](assignment-requirements.md)

### 2. 项目文档初始化

已建立基础项目文档：

- [README](../README.md)
- [AGENTS.md](../AGENTS.md)
- [交付验收清单](delivery-checklist.md)
- [MVP 计划](mvp-plan.md)
- [演进方案](evolution-plan.md)
- [技术决策](technical-decisions.md)

### 3. AI 协作规范

已明确 AI 开发过程要求：

- 必须先等开发者提出需求。
- AI 先给 spec。
- 开发者确认 spec 后，AI 再给 plan。
- 最后根据 plan 以 TDD 方式实现代码。

对应文档：

- [AI 开发流程规范](development-process.md)
- [AI 使用说明](ai-usage/)

### 4. 架构基线

已确认架构采用 DDD 与 Clean Architecture 混合方式。

已明确：

- domain、application、interfaces、infrastructure 分层职责。
- 依赖方向。
- 领域模型候选。
- 状态流转。
- 请求生命周期。
- 后续演进扩展点。

对应文档：

- [架构文档](architecture.md)

### 5. TDD 与测试规范

已建立测试规范和质量门：

- 严格 TDD。
- 测试矩阵。
- 测试目录规范。
- 测试最低要求。
- 测试运行手册。
- pre-commit 纳入 pytest。

对应文档：

- [测试策略与 TDD](testing/TESTING_STRATEGY.md)
- [测试矩阵](testing/TESTING_MATRIX.md)
- [测试目录规范](testing/TESTING_LAYOUT.md)
- [测试要求](testing/TESTING_REQUIREMENTS.md)
- [测试运行手册](testing/TESTING_RUNBOOK.md)

### 6. Python 项目骨架

已完成 Python 项目骨架搭建：

- 使用 Python 3.12。
- 使用 uv 管理 Python、虚拟环境和依赖。
- 使用 `uv.lock` 锁定完整依赖树。
- 创建 DDD + Clean Architecture 目录结构。
- 配置 ruff、mypy、pytest、pre-commit、import-linter。
- 增加 import smoke test。

对应文件：

- [pyproject.toml](../pyproject.toml)
- [uv.lock](../uv.lock)
- [.python-version](../.python-version)
- [.pre-commit-config.yaml](../.pre-commit-config.yaml)
- [notification_service package](../src/notification_service/__init__.py)
- [import smoke test](../tests/unit/test_package_import.py)

### 7. AI 使用说明目录化

已将原单文件 AI 使用说明拆成目录结构：

- [AI 使用说明总览](ai-usage/README.md)
- [AI 协作过程](ai-usage/sessions.md)
- [开发者工程决策与取舍](ai-usage/decisions.md)

### 8. Phase 1：提交通知任务 API

已完成 `POST /notifications` 的第一版垂直切片：

- 支持 `X-Internal-Token` 内部鉴权。
- 校验 `url`、`method`、`headers`、`body`、`idempotency_key`、`max_attempts`。
- 合法请求返回 `202 Accepted`、`task_id` 和 `pending`。
- 创建 `NotificationTask` 领域模型和 `SubmitNotificationUseCase`。
- 初始实现使用 in-memory repository 完成 API 到 use case 的闭环，Phase 3 后默认实现已切换为 SQLite repository。
- 按 DDD 业务域补充 `notification` 下的 unit 和 integration 测试。

对应文件：

- [domain models](../src/notification_service/domain/models.py)
- [application use cases](../src/notification_service/application/use_cases.py)
- [application ports](../src/notification_service/application/ports.py)
- [in-memory repository](../src/notification_service/infrastructure/repositories.py)
- [id generator](../src/notification_service/infrastructure/id_generator.py)
- [FastAPI adapter](../src/notification_service/interfaces/api.py)
- [API schemas](../src/notification_service/interfaces/schemas.py)

### 9. Phase 2：任务状态查询 API

已完成 `GET /notifications/{task_id}`：

- 支持 `X-Internal-Token` 内部鉴权。
- 查询存在任务时返回 `task_id`、`status`、`attempt_count`、`max_attempts`、`last_error`、`next_attempt_at`。
- 查询不存在任务时返回 `404 Not Found`。
- 查询操作不改变任务状态。
- `last_error` 和 `next_attempt_at` 会在投递失败和重试阶段写入真实值。
- 按 DDD 业务域补充 `notification` 下的 unit 和 integration 测试。

对应文件：

- [application DTOs](../src/notification_service/application/dto.py)
- [application use cases](../src/notification_service/application/use_cases.py)
- [FastAPI adapter](../src/notification_service/interfaces/api.py)
- [API schemas](../src/notification_service/interfaces/schemas.py)
- [notification unit tests](../tests/unit/notification/)
- [notification integration tests](../tests/integration/notification/)

### 10. Phase 3：SQLite 持久化

已完成 SQLite + SQLAlchemy 持久化：

- `POST /notifications` 创建任务时写入 SQLite。
- `GET /notifications/{task_id}` 从 SQLite 读取任务。
- 相同 `idempotency_key` 返回已有任务。
- 使用同一个 SQLite 文件重新创建 app 后，仍可查询之前创建的任务。
- 建立 `notification_tasks` 表。
- 建立 `delivery_attempts` 预留表。
- 使用 SQLAlchemy `Base.metadata.create_all(engine)` 初始化表结构。
- 本阶段不引入 Alembic，后续生产化再演进。

对应文件：

- [database helpers](../src/notification_service/infrastructure/database.py)
- [ORM models](../src/notification_service/infrastructure/orm_models.py)
- [SQLAlchemy repository](../src/notification_service/infrastructure/repositories.py)
- [repository integration tests](../tests/integration/notification/test_sqlalchemy_notification_repository.py)

### 11. Phase 4+5：外部投递、重试和进程内 worker

已完成自动投递 MVP 闭环：

- 增加 `DeliveryAttempt` 领域记录。
- 增加任务状态变化行为：delivering、succeeded、retrying、failed、dead_letter。
- 增加 `DispatchResult`、`DeliverNotificationTaskResult`、`NotificationDispatcher`、`DeliveryAttemptRepository` 和 `Clock` ports。
- 增加 `RetryPolicy`，支持 HTTP 2xx 成功、429/5xx/网络错误可重试、大多数 4xx 不重试。
- 增加 `DeliverNotificationTaskUseCase`，完成单任务投递、attempt 记录和状态更新。
- 增加 `SqlAlchemyDeliveryAttemptRepository`，写入并查询 `delivery_attempts`。
- 增加 `HttpNotificationDispatcher`，使用 `httpx` 执行外部 HTTP(S) 请求。
- 增加 `NotificationDeliveryWorker.tick()`，扫描到期任务并批量投递。
- FastAPI 支持通过 `DELIVERY_WORKER_ENABLED=true` 可选启动后台 worker。
- 增加 `delivering` 投递租约，锁超时后会重新扫描，避免 worker 崩溃造成永久卡住。
- 后台 worker loop 捕获单轮异常并继续下一轮。

对应文件：

- [domain models](../src/notification_service/domain/models.py)
- [application DTOs](../src/notification_service/application/dto.py)
- [application ports](../src/notification_service/application/ports.py)
- [retry policy](../src/notification_service/application/retry_policy.py)
- [delivery worker](../src/notification_service/application/worker.py)
- [application use cases](../src/notification_service/application/use_cases.py)
- [HTTP dispatcher](../src/notification_service/infrastructure/dispatchers.py)
- [system clock](../src/notification_service/infrastructure/clock.py)
- [repositories](../src/notification_service/infrastructure/repositories.py)
- [delivery unit tests](../tests/unit/notification/test_deliver_notification_task.py)
- [HTTP dispatcher unit tests](../tests/unit/notification/test_http_notification_dispatcher.py)
- [worker unit tests](../tests/unit/notification/test_notification_delivery_worker.py)

### 12. Phase 6：交付文档收尾

已完成作业交付前的文档收尾：

- README 增加问题理解、核心设计、MVP 能力、可靠性语义、边界取舍和演进方向。
- 新增交付验收清单，对照 PDF 作业要求检查当前覆盖情况。
- 更新 process 和 AI usage，记录 Phase 4+5 已提交和 Phase 6 收尾过程。
- 复查文档口径，避免描述超出当前代码能力。

对应文件：

- [README](../README.md)
- [交付验收清单](delivery-checklist.md)
- [AI 协作过程](ai-usage/sessions.md)
- [项目进度与规划](process.md)

### 13. Phase 7：可观测性与人工补偿增强

已完成代码实现，待开发者审阅后提交：

- 增加 `GET /notifications/{task_id}/attempts`，用于查询单个任务的投递尝试明细。
- 增加 `GET /notifications/dead-letter`，用于查询近期 dead letter 任务。
- 增加 `POST /notifications/{task_id}/retry`，用于对 `failed` 或 `dead_letter` 任务发起人工重试。
- 增加关键路径结构化日志，覆盖任务提交、投递结果、人工重试和 worker tick 异常。
- 增加 GitHub Actions CI，执行 uv 依赖同步和 pre-commit 质量门。
- 新增 API 示例文档，方便本地演示和审阅。

对应文件：

- [API schemas](../src/notification_service/interfaces/schemas.py)
- [FastAPI adapter](../src/notification_service/interfaces/api.py)
- [application use cases](../src/notification_service/application/use_cases.py)
- [repositories](../src/notification_service/infrastructure/repositories.py)
- [GitHub Actions CI](../.github/workflows/ci.yml)
- [API 示例](api-examples.md)

## 已完成提交

- `16203cc docs: initialize project guidelines`
- `443b797 chore: scaffold python project`
- `e2aca43 docs: organize ai usage notes`
- `0e3317d docs: add project progress tracker`
- `a26cb96 feat: add notification submission api`
- `d4fbf08 feat: add notification status api`
- `2d33e6a feat: add sqlite persistence`
- `828897e feat: add delivery worker`
- `d831930 docs: add delivery checklist`
- `126de70 fix: recover stale delivery tasks`

## 下一阶段目标

MVP 核心闭环已完成，下一阶段建议进入生产化增强。历史阶段记录如下。

### Phase 1：提交通知任务 API

目标：

- 实现 `POST /notifications`。
- 支持内部 token 鉴权。
- 校验目标 URL、method、headers、body、idempotency_key、max_attempts。
- 创建通知任务并返回 `202 Accepted` 和 `task_id`。

状态：

- 已完成。
- 初始实现使用 in-memory repository。
- SQLite 持久化已在 Phase 3 完成。

### Phase 2：任务状态查询 API

目标：

- 实现 `GET /notifications/{task_id}`。
- 返回任务状态、尝试次数、最近错误、下次重试时间。

状态：

- 已完成。
- 默认 repository 已在 Phase 3 切换为 SQLite。
- `last_error` 和 `next_attempt_at` 会在投递失败和重试阶段更新。

### Phase 3：持久化实现

目标：

- 使用 SQLite + SQLAlchemy 实现任务持久化。
- 建立 `notification_tasks` 和 `delivery_attempts`。
- 在 `tests/integration/notification/` 下补充 repository integration tests。

状态：

- 已完成。
- MVP 使用 SQLAlchemy `create_all` 管理表结构。
- Alembic 作为后续生产化演进项。

### Phase 4：投递与重试

目标：

- 实现 httpx 投递 adapter。
- 实现成功、可重试失败、不可重试失败判定。
- 实现固定退避和 dead_letter。
- 补充 fake dispatcher、MockTransport 或本地服务测试。

状态：

- 已完成。
- 当前使用固定退避：1m、5m、15m、1h。
- jitter 作为后续多 worker 或高并发重试阶段演进项。

### Phase 5：进程内 worker

目标：

- 实现进程内定时 worker。
- 扫描待投递和到期重试任务。
- 每 2 秒扫描一次，每批最多 10 条。

状态：

- 已完成。
- 默认关闭，可通过 `DELIVERY_WORKER_ENABLED=true` 启动。

### Phase 6：文档收尾

目标：

- 更新 README 运行方式和 API 示例。
- 更新架构文档中的实际实现细节。
- 更新 AI 使用说明。
- 检查作业要求是否全部覆盖。

状态：

- 已完成。

### Phase 7：生产化增强

目标：

- 增加结构化日志和失败排障信息。
- 增加投递尝试查询 API、手动重试 API 和 dead letter 查询 API。
- 增加 GitHub Actions CI 和 API 示例文档。
- 评估 Alembic、PostgreSQL、队列化 worker 和多 worker 并发控制。

状态：

- 当前实现已完成，待开发者审阅后提交。
- metrics、tracing、Alembic、PostgreSQL、队列化 worker 和多 worker 并发控制继续作为后续生产化演进项。

## 暂不做事项

以下事项已明确不作为第一版 MVP 目标：

- 微服务拆分。
- Kafka 或完整消息队列。
- 可视化管理后台。
- 复杂供应商配置平台。
- 多区域灾备。
- Docker 强制要求。
- 恰好一次投递承诺。

## 每阶段完成标准

每个开发阶段完成前必须满足：

- spec 已确认。
- plan 已确认。
- TDD 流程已执行。
- 相关测试已添加并通过。
- `uv run pre-commit run --all-files` 已通过。
- 相关文档已更新。
- AI 使用说明已记录本阶段协作和关键决策。
