# rc_nature

AI Coding 作业：API 通知系统设计与实现。

仓库名与当前项目文件夹名一致，均为 `rc_nature`。

本项目目标是设计并实现一个内部服务：业务系统把需要调用的外部 HTTP(S) 通知请求提交给本服务，本服务负责尽可能可靠地投递到目标供应商地址。

## 当前状态

项目已完成需求整理、文档初始化、Python 项目骨架搭建、通知任务提交 API、任务状态查询 API、SQLite 持久化、外部 HTTP 投递、重试判定和可选进程内 worker。

当前尚未实现分布式 worker 锁、队列化调度、管理后台和复杂供应商治理。

## 文档导航

- [作业要求整理](docs/assignment-requirements.md)：从 PDF 作业说明中提取的完整要求。
- [AI 开发流程规范](docs/development-process.md)：规定需求、spec、确认、plan、代码实现的协作顺序。
- [项目进度与规划](docs/process.md)：记录已完成任务、当前状态和后续开发计划。
- [技术决策](docs/technical-decisions.md)：记录技术栈、依赖管理、质量工具和 MVP 默认值。
- [架构文档](docs/architecture.md)：DDD 与 Clean Architecture 混合架构、分层职责和目录结构。
- [MVP 计划](docs/mvp-plan.md)：第一版系统边界、可靠性策略和演进方向。
- [演进方案](docs/evolution-plan.md)：从 MVP 到队列化、多 worker、供应商治理和高可用的路线图。
- [测试策略与 TDD](docs/testing/TESTING_STRATEGY.md)：规定严格 TDD、测试层级和 AI 测试要求。
- [AI 使用说明](docs/ai-usage/)：最终提交时需要补充的 AI 协作记录。
- [AGENTS.md](AGENTS.md)：给 AI 编码助手的项目工作指南。

## 交付物要求

最终 GitHub 仓库需要包含：

1. README 或设计文档：说明问题理解、整体架构、核心设计、关键工程决策与取舍。
2. 最小可行代码实现，也就是 MVP。
3. AI 使用说明：说明 AI 在哪些地方提供帮助、哪些建议没有采纳、哪些关键决策由开发者自己做出以及原因。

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

## 下一步建议

1. 为手动重试和 dead letter 查询 API 编写 spec。
2. 增加更完整的日志、metrics 和投递排障信息。
3. 评估是否需要 Alembic、PostgreSQL 或队列化 worker。
4. 持续更新 `docs/ai-usage/`。
