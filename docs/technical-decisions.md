# 技术决策

本文档记录当前项目已确认的技术决策。后续如有变更，应同步更新本文件和相关文档。

## 语言与依赖管理

- Python 版本：3.12。
- Python 管理工具：uv。
- 项目 Python 版本文件：`.python-version`。
- 依赖定义文件：`pyproject.toml`。
- 依赖锁定文件：`uv.lock`。

直接依赖和开发依赖在 `pyproject.toml` 中使用精确版本，完整依赖树由 `uv.lock` 锁定。

## Runtime 技术栈

- FastAPI：HTTP API 框架。
- SQLAlchemy：数据库访问。
- SQLite：MVP 本地持久化。
- httpx：外部 HTTP(S) 投递。
- uvicorn：本地 ASGI 服务运行。

## 数据库表管理

- MVP 使用 SQLAlchemy metadata 初始化表结构。
- 初始化方式：`Base.metadata.create_all(engine)`。
- 本阶段不引入 Alembic。
- 不使用 Alembic 的原因：
  - MVP 表结构少，变更频率低。
  - 当前目标是验证可靠持久化闭环。
  - Alembic 会增加迁移目录、命令、版本管理和说明成本。
- 后续进入生产化部署、多环境管理或表结构频繁变更时，再引入 Alembic migration。

## 开发与质量工具

MVP 必选：

- pytest：测试框架。
- httpx2：Starlette/FastAPI `TestClient` 依赖，避免测试运行时退回旧 `httpx` 兼容路径。
- pytest-cov：覆盖率观察。
- ruff：lint 与 format check。
- mypy：静态类型检查。
- pre-commit：本地质量门。
- import-linter：Clean Architecture 依赖方向检查。

质量增强：

- bandit：Python 安全静态扫描。
- pip-audit：依赖漏洞检查。
- deptry：依赖使用情况检查。

## pre-commit 质量门

pre-commit 默认通过 `uv run` 使用锁定环境执行。

当前质量门至少包含：

- `uv run ruff check .`
- `uv run ruff format --check .`
- `uv run mypy src`
- `uv run lint-imports`
- `uv run pytest`

GitHub Actions CI 执行同一套质量门：

- `python -m pip install uv==0.9.15`
- `uv sync --locked --group dev`
- `uv run pre-commit run --all-files`

AI 每次修改代码后必须运行：

```sh
uv run pre-commit run --all-files
```

## MVP 默认值

- API：
  - `POST /notifications`
  - `GET /notifications/{task_id}`
  - `GET /notifications/{task_id}/attempts`
  - `GET /notifications/dead-letter`
  - `POST /notifications/{task_id}/retry`
- 投递成功：HTTP 2xx。
- 可重试失败：timeout、网络错误、HTTP 429、HTTP 5xx。
- 不可重试失败：大多数 HTTP 4xx。
- 最大尝试次数：5。
- 单次外部请求超时：5 秒。
- 退避间隔：1m、5m、15m、1h。
- jitter：MVP 暂不实现，后续进入多 worker 或高并发重试阶段再加入。
- 任务状态：pending、delivering、retrying、succeeded、failed、dead_letter。
- 手动重试：仅允许 `failed` 和 `dead_letter` 回到 `retrying`，成功响应为 `202 Accepted`。
- 人工重试语义：`max_attempts` 表示自动投递上限；人工重试保留历史 `attempt_count` 和原始 `last_error`，总尝试次数可超过 `max_attempts`。
- dead letter 查询默认 limit：50，最大 100。
- 持久化表：`notification_tasks`、`delivery_attempts`。
- 内部鉴权：`X-Internal-Token`，从环境变量读取。
- worker 扫描间隔：2 秒。
- worker batch size：10。
- delivering lock timeout：5 分钟，超时后重新纳入 worker 扫描。
- Docker：MVP 第一版不强制。
- CI：使用 GitHub Actions 执行 uv 依赖同步和 pre-commit。
