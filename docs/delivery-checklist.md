# 交付验收清单

本文档对照作业要求，检查当前仓库的交付覆盖情况。

## 仓库要求

| 要求 | 状态 | 说明 |
| --- | --- | --- |
| 通过 GitHub 仓库提交 | 已准备 | 当前仓库名为 `rc_nature`，符合 `rc_{nickname}` 格式。 |
| 包含 README 或设计文档 | 已覆盖 | [README](../README.md)、[架构文档](architecture.md)、[MVP 计划](mvp-plan.md)、[技术决策](technical-decisions.md)。 |
| 包含 MVP 代码实现 | 已覆盖 | 已实现任务提交、状态查询、投递尝试查询、dead letter 查询、手动重试、SQLite 持久化、HTTP 投递、重试判定、投递租约恢复、结构化日志、CI 和可选 worker。 |
| 包含 AI 使用说明 | 已覆盖 | [AI 使用说明](ai-usage/README.md)、[协作过程](ai-usage/sessions.md)、[开发者工程决策与取舍](ai-usage/decisions.md)。 |

## 设计说明要求

| 要求 | 状态 | 对应内容 |
| --- | --- | --- |
| 对问题的理解 | 已覆盖 | README 的“问题理解”，以及 [作业要求整理](assignment-requirements.md)。 |
| 整体架构与核心设计 | 已覆盖 | README 的“核心设计”，以及 [架构文档](architecture.md)。 |
| 关键工程决策与取舍 | 已覆盖 | README 的“可靠性语义”和“边界与取舍”，以及 [技术决策](technical-decisions.md)。 |
| 系统解决的问题 | 已覆盖 | README 的“MVP 能力”和 [MVP 计划](mvp-plan.md)。 |
| 系统明确不解决的问题 | 已覆盖 | README 的“边界与取舍”和 [MVP 计划](mvp-plan.md)。 |
| 通知投递语义 | 已覆盖 | 采用至少一次投递，不承诺恰好一次。 |
| 外部系统失败处理 | 已覆盖 | HTTP 429/5xx、timeout、网络错误进入重试；大多数 HTTP 4xx 不重试；超过最大次数进入 `dead_letter`；stale `delivering` 会在锁超时后恢复扫描。 |
| 过度设计取舍 | 已覆盖 | [开发者工程决策与取舍](ai-usage/decisions.md) 记录了 Kafka、微服务、管理后台、复杂供应商平台等事项为何不进入第一版。 |
| 未来演进方案 | 已覆盖 | README 的“演进方向”和 [演进方案](evolution-plan.md)。 |

## MVP 能力检查

| 能力 | 状态 | 说明 |
| --- | --- | --- |
| 提交通知任务 API | 已实现 | `POST /notifications`。 |
| 任务状态查询 API | 已实现 | `GET /notifications/{task_id}`。 |
| 投递尝试查询 API | 已实现 | `GET /notifications/{task_id}/attempts`。 |
| dead letter 查询 API | 已实现 | `GET /notifications/dead-letter`，支持 `limit`。 |
| 手动重试 API | 已实现 | `POST /notifications/{task_id}/retry`，支持 `failed` 和 `dead_letter`。 |
| 内部鉴权 | 已实现 | `X-Internal-Token`。 |
| 幂等提交 | 已实现 | 相同 `idempotency_key` 返回已有任务。 |
| 持久化 | 已实现 | SQLite + SQLAlchemy，表为 `notification_tasks` 和 `delivery_attempts`。 |
| 外部 HTTP 投递 | 已实现 | `HttpNotificationDispatcher` 使用 `httpx`，当前 body 支持 JSON-compatible 数据结构。 |
| 重试判定 | 已实现 | 2xx 成功，429/5xx/网络错误/timeout 可重试，大多数 4xx 不重试。 |
| 重试调度 | 已实现 | 固定退避：1m、5m、15m、1h。 |
| 失败归档 | 已实现 | 达到最大尝试次数后进入 `dead_letter`。 |
| 投递租约恢复 | 已实现 | `delivering` 任务锁超时后会重新被 worker 扫描，降低 worker 崩溃导致任务卡死的风险。 |
| 结构化日志 | 已实现 | 提交、投递结果、人工重试和 worker 异常均记录稳定事件名。 |
| worker | 已实现 | 进程内 worker 默认关闭，可用 `DELIVERY_WORKER_ENABLED=true` 开启。 |
| 测试与质量门 | 已实现 | pytest、ruff、mypy、import-linter、pre-commit 和 GitHub Actions CI。 |

## 暂不覆盖项

| 项目 | 原因 | 后续演进 |
| --- | --- | --- |
| 恰好一次投递 | 通用 HTTP 场景无法可靠承诺。 | 通过调用方或供应商幂等能力降低重复投递影响。 |
| 分布式 worker 锁 | MVP 单实例演示无需承担复杂并发控制。 | 多 worker 阶段引入行锁、乐观锁或队列可见性超时。 |
| 消息队列 | 当前流量假设较小，队列会增加部署成本。 | 流量增长后引入 Redis Queue、RabbitMQ、SQS 或 Kafka。 |
| 管理后台 | 作业重点是可靠投递核心机制，当前通过 API 支持排障和人工补偿。 | 后续增加运营后台。 |
| form/raw/XML/multipart body | MVP 先支持 JSON-compatible body。 | 后续增加 `body_encoding` 和供应商适配层。 |
| Alembic migration | MVP 表结构少，使用 `create_all` 足够。 | 多环境部署或频繁变更时引入。 |
| 复杂供应商治理 | 初版允许调用方直接提交目标请求。 | 后续增加供应商配置、签名、限流、熔断和优先级。 |

## 当前验证命令

```sh
uv run pytest
uv run pre-commit run --all-files
```
