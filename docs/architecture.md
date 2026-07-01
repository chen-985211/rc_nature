# 架构文档

本文档描述 API 通知系统的整体架构。当前项目采用 DDD 与 Clean Architecture 的混合架构：用 DDD 表达核心业务概念和状态变化，用 Clean Architecture 约束依赖方向和技术细节边界。

## 架构目标

- 让可靠投递的核心规则独立于 Web 框架、数据库和 HTTP 客户端。
- 让第一版 MVP 保持简单，同时为后续队列化、多 worker、供应商治理留下清晰扩展点。
- 让代码结构能直接反映业务语言，例如通知任务、投递尝试、重试策略、失败归档。
- 避免把 FastAPI、SQLAlchemy、SQLite、httpx 等技术细节泄漏到领域模型中。

## 为什么采用混合架构

DDD 适合本项目的原因：

- 通知任务存在明确生命周期，例如 pending、delivering、succeeded、retrying、failed。
- 失败处理和重试策略是核心业务规则，不应散落在 controller 或 worker 中。
- 后续可能出现 provider、rate limit、dead letter、manual retry 等业务概念，需要可演进的模型。

Clean Architecture 适合本项目的原因：

- 投递系统需要替换基础设施的能力，例如 SQLite 到 PostgreSQL、进程内 worker 到消息队列。
- 外部 HTTP 调用、数据库、调度器都属于可替换细节。
- 测试核心规则时不应该依赖真实网络和真实数据库。

混合方式：

- 领域层使用 DDD 的实体、值对象、领域服务和领域事件表达核心规则。
- 应用层使用 Clean Architecture 的 use case 和 port 编排业务流程。
- 基础设施层实现 repository、HTTP client、clock、transaction 等接口。
- 接口层只做协议转换，不承载核心业务判断。

## 总体架构

```mermaid
flowchart LR
  Business["业务系统"] --> Api["HTTP API Adapter"]
  Api --> UseCases["Application Use Cases"]
  Worker["Worker Adapter"] --> UseCases
  UseCases --> Domain["Domain Model"]
  UseCases --> Ports["Ports"]
  Infra["Infrastructure Adapters"] --> Ports
  Infra --> DB["SQLite or PostgreSQL"]
  Infra --> Vendor["External HTTP APIs"]
```

依赖方向：

- `domain` 不依赖任何外层模块。
- `application` 依赖 `domain`，并定义对外部能力的抽象接口。
- `interfaces` 调用 `application`，负责 HTTP API、worker 入口、请求响应转换。
- `infrastructure` 实现 `application` 定义的接口，负责数据库、HTTP 客户端和系统时间等技术细节。

## 分层职责

### Domain Layer

负责表达业务核心，不关心数据库、HTTP 框架、消息队列。

核心对象：

- `NotificationTask`：通知任务聚合根，维护状态、目标请求、重试信息和投递结果。
- `DeliveryAttempt`：一次投递尝试，记录开始时间、结束时间、结果、错误原因。
- `TargetRequest`：目标 HTTP 请求，包含 URL、method、headers、body。
- `TaskStatus`：任务状态枚举，例如 pending、delivering、retrying、succeeded、failed、dead_letter。

核心规则：

- 任务创建后必须先持久化，再进入可投递状态。
- 同一个任务可以被尝试投递多次，因此投递语义是至少一次。
- 成功响应会将任务标记为 succeeded。
- 可恢复失败会根据重试策略进入 retrying 并设置 `next_attempt_at`。
- 不可恢复失败或超过最大次数后进入 failed 或 dead_letter。
- 领域层不直接发送 HTTP 请求，只判断投递结果应该如何影响任务状态。
- 当前实现中，任务状态变化行为放在 `NotificationTask`，重试判定由 application 层的 `RetryPolicy` 编排。

### Application Layer

负责编排 use case，调用领域对象完成状态变化，并通过 port 访问外部能力。

主要 use case：

- `SubmitNotificationUseCase`：接收内部系统提交的通知请求，创建并保存任务，返回 task id。
- `NotificationDeliveryWorker`：查找到期任务并逐个触发投递。
- `DeliverNotificationTaskUseCase`：执行单个任务投递流程，记录结果并更新状态。
- `GetNotificationStatusUseCase`：根据 task id 查询任务状态。
- `GetDeliveryAttemptsUseCase`：根据 task id 查询投递尝试明细。
- `ListDeadLetterTasksUseCase`：查询近期 dead letter 任务，支持 limit。
- `ManualRetryNotificationUseCase`：对 `failed` 或 `dead_letter` 任务发起人工重试。

应用层 port：

- `NotificationTaskRepository`：保存和查询通知任务。
- `DeliveryAttemptRepository`：保存投递尝试记录，MVP 可合并在任务仓储中。
- `NotificationDispatcher`：发送外部 HTTP 请求。
- `Clock`：提供当前时间，便于测试重试时间。
- `IdGenerator`：生成任务 ID。

### Interface Layer

负责输入输出协议转换，不写核心业务规则。

第一版接口：

- `POST /notifications`：提交通知任务。
- `GET /notifications/{task_id}`：查询任务状态。
- `GET /notifications/{task_id}/attempts`：查询投递尝试明细。
- `GET /notifications/dead-letter`：查询 dead letter 任务。
- `POST /notifications/{task_id}/retry`：人工重新投递失败任务。

Worker 入口：

- 进程内定时 worker 周期性调用 `NotificationDeliveryWorker.tick()`。
- 后续替换为队列消费者时，只替换 worker adapter，不改变领域层和核心 use case。

### Infrastructure Layer

负责实现技术细节。

第一版实现：

- SQLite 保存任务和投递尝试。
- SQLAlchemy 实现 repository。
- httpx 实现 `NotificationDispatcher`，当前 adapter 为 `HttpNotificationDispatcher`。
- 系统时间实现 `Clock`。
- UUID 实现 `IdGenerator`。

后续可替换实现：

- SQLite 替换为 PostgreSQL。
- 进程内 worker 替换为 RabbitMQ、SQS、Kafka 或 Redis Queue 消费者。
- httpx 可替换为带熔断、限流和连接池策略的 HTTP client adapter。

## 建议目录结构

第一版建议使用以下 Python 包结构：

```text
src/
  notification_service/
    __init__.py
    domain/
      __init__.py
      models.py
      policies.py
      events.py
      errors.py
    application/
      __init__.py
      ports.py
      use_cases.py
      dto.py
      retry_policy.py
      worker.py
    interfaces/
      __init__.py
      api.py
      schemas.py
    infrastructure/
      __init__.py
      database.py
      orm_models.py
      repositories.py
      dispatchers.py
      clock.py
    main.py
tests/
  unit/
  integration/
```

目录说明：

- `domain`：纯业务规则，可以被单元测试直接覆盖。
- `application`：用例编排和端口定义，不导入 FastAPI、SQLAlchemy、httpx。
- `interfaces`：FastAPI 路由、请求响应 schema、后台 worker 生命周期装配。
- `infrastructure`：数据库、ORM、外部 HTTP、事务等技术实现。
- `main.py`：组装依赖并启动服务。

## 领域模型设计

### NotificationTask 聚合

建议字段：

- `id`：任务 ID。
- `target_request`：目标 HTTP 请求。
- `status`：当前状态。
- `attempt_count`：已尝试次数。
- `max_attempts`：最大尝试次数。
- `next_attempt_at`：下一次可投递时间。
- `last_error`：最近失败原因。
- `delivery_lock_expires_at`：投递租约过期时间，用于恢复 stale `delivering` 任务。
- `created_at`、`updated_at`：创建和更新时间。
- `idempotency_key`：调用方提供的幂等键，可选。

建议行为：

- `mark_delivering(started_at, lock_timeout)`。
- `mark_succeeded()`。
- `mark_failed(error_message)`。
- `mark_retrying(error_message, next_attempt_at)`。
- `mark_dead_letter(error_message)`。
- `is_deliverable()`。

### DeliveryAttempt

建议字段：

- `id`：尝试记录 ID。
- `task_id`：所属任务 ID。
- `attempt_no`：第几次尝试。
- `started_at`、`finished_at`。
- `status_code`：外部响应状态码，可为空。
- `success`：是否成功。
- `error_message`：错误信息。

### RetryPolicy

建议规则：

- HTTP 2xx 视为成功。
- HTTP 429 和 5xx 可重试。
- 网络连接错误和超时可重试。
- 大多数 4xx 不重试。
- MVP 使用固定退避：1 分钟、5 分钟、15 分钟、1 小时。
- MVP 使用固定退避，后续多 worker 或高并发阶段再加入 jitter。

## 状态流转

```mermaid
stateDiagram-v2
  [*] --> pending
  pending --> delivering
  retrying --> delivering
  delivering --> succeeded
  delivering --> retrying
  delivering --> failed
  delivering --> dead_letter
  failed --> retrying
  dead_letter --> retrying
```

状态说明：

- `pending`：任务已保存，等待首次投递。
- `delivering`：worker 正在投递。
- `retrying`：投递失败，等待下一次重试。
- `succeeded`：投递成功，终态。
- `failed`：投递失败且暂不再自动重试。
- `dead_letter`：可重试失败达到最大尝试次数，需要人工关注或人工补偿。
- `failed` 和 `dead_letter` 可通过人工重试 API 回到 `retrying`，等待 worker 再次投递。人工重试保留历史 `attempt_count` 和原始 `last_error`，因此总尝试次数可以超过 `max_attempts`。

## 请求生命周期

```mermaid
sequenceDiagram
  participant Client as "业务系统"
  participant API as "HTTP API"
  participant App as "SubmitNotificationUseCase"
  participant Repo as "NotificationTaskRepository"
  participant Worker as "Worker"
  participant Dispatcher as "NotificationDispatcher"
  participant Vendor as "外部供应商 API"

  Client->>API: "POST /notifications"
  API->>App: "submit command"
  App->>Repo: "save task"
  App-->>API: "task id"
  API-->>Client: "202 Accepted"
  Worker->>App: "dispatch due tasks"
  App->>Repo: "load or recover due task"
  App->>Repo: "mark delivering with lease"
  App->>Dispatcher: "send target request"
  Dispatcher->>Vendor: "HTTP request"
  Vendor-->>Dispatcher: "HTTP response or error"
  Dispatcher-->>App: "delivery result"
  App->>Repo: "update status and attempt"
```

## 事务边界

当前 MVP 事务边界：

- 提交任务：创建任务和保存任务在一个事务内完成。
- 领取任务：worker 查询 due task 后，由 use case 将任务标记为 `delivering` 并设置投递租约。
- 投递结果落库：当前实现分别保存 attempt 和最终 task 状态；如果中途崩溃，过期的 `delivering` 任务会重新进入扫描。
- 人工重试：只允许 `failed` 或 `dead_letter` 任务回到 `retrying`，并保留历史 attempt 记录。

理想生产化事务边界：

- 查询可投递任务并标记为 delivering 应在一个事务内完成。
- 记录 attempt 和更新 task 状态应在一个事务内完成，或通过 Unit of Work 明确管理。

注意：

- 不要把外部 HTTP 请求包在数据库事务中太久。
- MVP 单 worker 时使用投递租约恢复 stale `delivering`，不实现分布式锁。
- 多 worker 阶段需要数据库行锁、乐观锁或队列可见性超时来避免同一任务被并发投递。

## 幂等与重复投递

本系统选择至少一次投递，因此重复投递是允许发生的故障恢复结果。

第一版策略：

- 请求中支持可选 `idempotency_key`。
- 如果同一调用方重复提交相同幂等键，可以返回已有 task id。
- 投递给外部供应商时尽量透传 `Idempotency-Key` 或业务事件 ID。

不承诺：

- 不承诺全局恰好一次。
- 不承诺外部供应商一定能幂等处理。
- 不承诺根据供应商业务返回体判断是否成功。

## 与演进方案的关系

当前架构的扩展点对应 [演进方案](evolution-plan.md)：

- 替换数据库：只替换 infrastructure repository。
- 引入队列：增加 queue adapter，worker 入口改为消费者，use case 不变。
- 多 worker：加强 repository 锁和任务领取策略，领域模型基本不变。
- 供应商治理：在 domain 中增加 Provider、ProviderPolicy 等概念，在 infrastructure 中增加签名和限流 adapter。
- 可观测性：当前已在 application 边界记录结构化日志；后续可继续增加 metrics 和 tracing，不侵入领域规则。

## 第一版不采用的复杂设计

- 不拆分微服务。
- 不引入完整 CQRS 或 Event Sourcing。
- 不把所有字段和行为都抽象成复杂领域事件。
- 不实现通用工作流引擎。
- 不把供应商适配平台作为 MVP。
- 不为单机 MVP 自研分布式锁。

这些能力可能在后续阶段有价值，但第一版会优先保证清晰、可运行、可测试。
