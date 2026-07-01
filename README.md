# rc_nature

AI Coding 作业：API 通知系统设计与实现。

仓库名与当前项目文件夹名一致，均为 `rc_nature`。

本项目目标是设计并实现一个内部服务：业务系统把需要调用的外部 HTTP(S) 通知请求提交给本服务，本服务负责尽可能可靠地投递到目标供应商地址。

## 问题理解

企业内部多个业务系统都可能在关键事件发生后通知外部供应商，例如广告系统、CRM 或库存系统。不同供应商的 URL、Header 和 Body 格式不同，如果每个业务系统都直接处理外部 HTTP 调用，就会重复面对超时、网络失败、重试、状态追踪和长期失败补偿等问题。

本服务把这些横切问题集中起来：业务系统只提交“要通知谁、用什么 method/header/body 通知”，本服务负责先持久化任务，再异步投递和记录结果。业务系统不需要同步等待外部供应商响应。

## 当前状态

项目已完成需求整理、文档初始化、Python 项目骨架搭建、通知任务提交 API、任务状态查询 API、投递尝试查询 API、dead letter 查询 API、手动重试 API、SQLite 持久化、外部 HTTP 投递、重试判定、结构化日志、GitHub Actions CI 和可选进程内 worker。

当前尚未实现分布式 worker 锁、队列化调度、管理后台和复杂供应商治理。

## 核心设计

本项目采用 DDD 与 Clean Architecture 的混合架构。

- `domain`：表达通知任务、目标请求、投递尝试和任务状态流转。
- `application`：编排提交任务、查询状态、投递任务、重试判定和 worker tick。
- `interfaces`：提供 FastAPI 路由，并在应用启动时可选装配后台 worker。
- `infrastructure`：实现 SQLite/SQLAlchemy repository、httpx 外部投递、系统时钟和 ID 生成。

核心流程：

1. 业务系统调用 `POST /notifications` 提交通知任务。
2. 服务校验请求和内部 token。
3. 服务将任务保存到 SQLite 后立即返回 `202 Accepted` 和 `task_id`。
4. 可选 worker 周期性扫描 `pending` 或到期 `retrying` 任务。
5. 投递 use case 调用 `httpx` adapter 发送外部 HTTP 请求。
6. 系统记录 `delivery_attempts`，并更新任务状态、尝试次数、最近错误和下次重试时间。
7. 业务系统可通过 `GET /notifications/{task_id}` 查询当前状态，通过 `GET /notifications/{task_id}/attempts` 排查投递明细。
8. 运维或开发者可通过 `GET /notifications/dead-letter` 查看失败归档任务，并通过 `POST /notifications/{task_id}/retry` 对失败任务发起人工补偿。

## MVP 能力

- 内部 token 鉴权：`X-Internal-Token`。
- 提交通知任务：支持 URL、method、headers、JSON-compatible body、idempotency key 和最大尝试次数。
- 幂等提交：相同 `idempotency_key` 返回已有任务。
- SQLite 持久化：任务和投递尝试均落库。
- 状态查询：返回状态、尝试次数、最大尝试次数、最近错误和下次重试时间。
- 外部 HTTP 投递：通过 `httpx` 发送目标请求。
- 失败判定：HTTP 2xx 成功，HTTP 429/5xx/网络错误/timeout 可重试，大多数 HTTP 4xx 不重试。
- 固定退避：1 分钟、5 分钟、15 分钟、1 小时。
- 失败归档：可重试失败达到最大尝试次数后进入 `dead_letter`。
- 投递租约恢复：`delivering` 任务锁超时后会重新进入扫描，避免 worker 崩溃后永久卡住。
- 投递尝试查询：可通过 API 查看某个任务的每次投递结果、状态码和错误信息。
- dead letter 查询：可通过 API 查询近期失败归档任务。
- 手动重试：对 `failed` 或 `dead_letter` 任务可发起人工重试，让任务重新进入投递队列，并保留原始失败原因。
- 结构化日志：关键提交、投递、人工重试和 worker 异常事件带有稳定事件名。
- GitHub Actions CI：在远端执行依赖同步和 pre-commit 质量门。
- 可选进程内 worker：默认关闭，可通过环境变量开启。

## 可靠性语义

本项目选择至少一次投递。

选择原因：

- 外部 HTTP 请求可能出现“供应商已处理，但本服务记录失败”的不确定状态。
- 不同供应商不一定支持幂等键或事务确认。
- 在通用 HTTP 通知场景中，承诺全局恰好一次并不真实。

因此，系统允许在恢复失败时重复投递同一个通知。调用方或供应商应尽量使用业务事件 ID、`idempotency_key` 或供应商侧去重机制来处理重复通知。

## 边界与取舍

当前 MVP 解决：

- 接收内部通知任务。
- 投递前持久化，降低请求丢失风险。
- 异步投递，不让业务系统等待供应商响应。
- 对可恢复失败做有限重试。
- 记录状态和投递尝试，任务状态和投递尝试均可通过 API 查询。
- 查询 dead letter 任务并对失败任务执行手动重试。

当前 MVP 暂不解决：

- 不保证恰好一次投递。
- 不解析供应商业务响应体。
- 不做供应商配置中心、签名平台或复杂路由规则。
- 不做管理后台。
- 不做分布式 worker 锁和多 worker 并发控制。
- 不引入 Kafka、RabbitMQ、Celery 等队列基础设施。
- 不强制 Docker。

这些取舍让第一版保持可运行、可测试、可解释，同时保留后续演进空间。

## 文档导航

- [作业要求整理](docs/assignment-requirements.md)：从 PDF 作业说明中提取的完整要求。
- [交付验收清单](docs/delivery-checklist.md)：对照作业要求检查当前仓库覆盖情况。
- [AI 开发流程规范](docs/development-process.md)：规定需求、spec、确认、plan、代码实现的协作顺序。
- [项目进度与规划](docs/process.md)：记录已完成任务、当前状态和后续开发计划。
- [技术决策](docs/technical-decisions.md)：记录技术栈、依赖管理、质量工具和 MVP 默认值。
- [架构文档](docs/architecture.md)：DDD 与 Clean Architecture 混合架构、分层职责和目录结构。
- [API 示例](docs/api-examples.md)：记录本地启动、提交、查询、dead letter 和手动重试的 curl 示例。
- [MVP 计划](docs/mvp-plan.md)：第一版系统边界、可靠性策略和演进方向。
- [演进方案](docs/evolution-plan.md)：从 MVP 到队列化、多 worker、供应商治理和高可用的路线图。
- [测试策略与 TDD](docs/testing/TESTING_STRATEGY.md)：规定严格 TDD、测试层级和 AI 测试要求。
- [AI 使用说明](docs/ai-usage/)：AI 协作记录、开发者工程决策和关键取舍说明。
- [AGENTS.md](AGENTS.md)：给 AI 编码助手的项目工作指南。

## 交付物要求

最终 GitHub 仓库需要包含：

1. README 或设计文档：说明问题理解、整体架构、核心设计、关键工程决策与取舍。
2. 最小可行代码实现，也就是 MVP。
3. AI 使用说明：说明 AI 在哪些地方参与协作、哪些关键决策由开发者做出以及原因。

## 技术栈

- Python 3.12
- uv
- FastAPI
- SQLAlchemy
- SQLite
- httpx
- httpx2
- pytest
- ruff
- mypy
- pre-commit
- import-linter
- bandit
- pip-audit
- deptry

依赖版本通过 `pyproject.toml` 中的精确版本和 `uv.lock` 锁定。

## 评审快速检查

评审者可以按下面顺序检查项目。

最短路径：

```sh
make review
make run
```

启动后打开 FastAPI Swagger UI：

```text
http://127.0.0.1:8000/docs
```

如需同时开启自动投递 worker：

```sh
make worker
```

如果当前环境没有 `make`，可以直接执行下面的原始命令。

1. 同步锁定依赖：

```sh
uv sync --locked --group dev
```

2. 运行完整质量门：

```sh
uv run pre-commit run --all-files
```

质量门包含：

- `ruff check .`
- `ruff format --check .`
- `mypy src`
- `lint-imports`
- `pytest`

3. 启动 API：

```sh
INTERNAL_API_TOKEN=dev-token uv run uvicorn notification_service.main:app --reload
```

4. 启动 API 并开启自动投递 worker：

```sh
INTERNAL_API_TOKEN=dev-token \
DELIVERY_WORKER_ENABLED=true \
DELIVERY_WORKER_INTERVAL_SECONDS=2 \
DELIVERY_WORKER_BATCH_SIZE=10 \
uv run uvicorn notification_service.main:app --reload
```

5. 验证核心 API：

- `POST /notifications`
- `GET /notifications/{task_id}`
- `GET /notifications/{task_id}/attempts`
- `GET /notifications/dead-letter`
- `POST /notifications/{task_id}/retry`

完整 curl 示例见 [API 示例](docs/api-examples.md)。

GitHub Actions CI 会在 `push` 和 `pull_request` 时执行同一套质量门。

## 本地开发

安装依赖：

```sh
uv sync --group dev
```

运行测试：

```sh
uv run pytest
```

运行最终质量门：

```sh
uv run pre-commit run --all-files
```

安装 Git hook：

```sh
uv run pre-commit install
```

本地启动 API：

```sh
INTERNAL_API_TOKEN=dev-token uv run uvicorn notification_service.main:app --reload
```

上面的命令只启动 API，适合提交任务和查询状态。要演示或运行自动可靠投递，请使用下面的 worker 启动命令。

默认数据库文件为 `./notification_service.db`。可以通过 `DATABASE_URL` 指定 SQLite 文件：

```sh
INTERNAL_API_TOKEN=dev-token \
DATABASE_URL=sqlite:///./local_notification_service.db \
uv run uvicorn notification_service.main:app --reload
```

启动自动投递 worker：

```sh
INTERNAL_API_TOKEN=dev-token \
DELIVERY_WORKER_ENABLED=true \
DELIVERY_WORKER_INTERVAL_SECONDS=2 \
DELIVERY_WORKER_BATCH_SIZE=10 \
uv run uvicorn notification_service.main:app --reload
```

当前 MVP 的请求 body 使用 JSON-compatible 数据结构发送；form、raw text、XML、multipart 等编码属于后续供应商适配层演进范围。

提交一个通知任务：

```sh
curl -X POST http://127.0.0.1:8000/notifications \
  -H 'Content-Type: application/json' \
  -H 'X-Internal-Token: dev-token' \
  -d '{
    "url": "https://vendor.example.com/callback",
    "method": "POST",
    "headers": {
      "Content-Type": "application/json"
    },
    "body": {
      "event_id": "evt_123"
    },
    "idempotency_key": "signup_evt_123",
    "max_attempts": 5
  }'
```

成功响应：

```json
{
  "task_id": "task_1",
  "status": "pending"
}
```

查询任务状态：

```sh
curl http://127.0.0.1:8000/notifications/task_1 \
  -H 'X-Internal-Token: dev-token'
```

成功响应：

```json
{
  "task_id": "task_1",
  "status": "succeeded",
  "attempt_count": 1,
  "max_attempts": 5,
  "last_error": null,
  "next_attempt_at": null
}
```

如果 worker 未开启，刚提交的任务通常保持 `pending`。开启 worker 后，任务会随投递结果变为 `succeeded`、`retrying`、`failed` 或 `dead_letter`。

查询投递尝试：

```sh
curl http://127.0.0.1:8000/notifications/task_1/attempts \
  -H 'X-Internal-Token: dev-token'
```

成功响应：

```json
{
  "task_id": "task_1",
  "attempts": [
    {
      "attempt_id": "task_1_attempt_1",
      "attempt_no": 1,
      "started_at": "2026-07-01T12:00:00",
      "finished_at": "2026-07-01T12:00:01",
      "status_code": 500,
      "success": false,
      "error_message": "HTTP 500"
    }
  ]
}
```

查询 dead letter 任务：

```sh
curl 'http://127.0.0.1:8000/notifications/dead-letter?limit=50' \
  -H 'X-Internal-Token: dev-token'
```

手动重试失败任务：

```sh
curl -X POST http://127.0.0.1:8000/notifications/task_1/retry \
  -H 'X-Internal-Token: dev-token'
```

成功时返回 `202 Accepted`。`max_attempts` 表示自动投递上限；人工重试是显式补偿动作，因此历史 `attempt_count` 会保留，后续总尝试次数可能超过 `max_attempts`。

## 测试与质量门

```sh
uv run pytest
uv run pre-commit run --all-files
```

当前质量门包含 ruff、ruff format check、mypy、import-linter 和 pytest。每次 AI 修改代码后都必须运行完整 pre-commit 验证。

## 演进方向

当流量、供应商数量或可靠性要求提升时，可以按以下顺序演进：

1. 在现有结构化日志基础上增加 metrics、tracing、投递延迟统计和告警。
2. 将 SQLite 替换为 PostgreSQL 或 MySQL，并引入 Alembic migration。
3. 引入队列，例如 Redis Queue、RabbitMQ、SQS 或 Kafka。
4. 支持多 worker、分布式锁、乐观并发控制和 per-provider rate limit。
5. 增加供应商配置、签名、限流、熔断和管理后台。

## 后续规划

1. 生产化部署前补充 Alembic migration 和 PostgreSQL 配置。
2. 多 worker 或高并发阶段引入队列、行锁或乐观并发控制。
3. 接入 Prometheus/OpenTelemetry，完善 metrics、tracing 和告警。
4. 根据真实运营需求增加管理后台和供应商配置治理。
5. 持续更新 `docs/process.md` 和 `docs/ai-usage/`。
