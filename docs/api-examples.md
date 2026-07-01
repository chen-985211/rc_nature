# API 示例

本文档记录本地演示通知服务的常用命令。示例默认使用 `dev-token` 作为内部 token。

## 启动 API

只启动 API：

```sh
INTERNAL_API_TOKEN=dev-token uv run uvicorn notification_service.main:app --reload
```

启动 API 并开启进程内 worker：

```sh
INTERNAL_API_TOKEN=dev-token \
DELIVERY_WORKER_ENABLED=true \
DELIVERY_WORKER_INTERVAL_SECONDS=2 \
DELIVERY_WORKER_BATCH_SIZE=10 \
uv run uvicorn notification_service.main:app --reload
```

默认数据库文件为 `./notification_service.db`。可以通过 `DATABASE_URL` 指定 SQLite 文件：

```sh
INTERNAL_API_TOKEN=dev-token \
DATABASE_URL=sqlite:///./local_notification_service.db \
uv run uvicorn notification_service.main:app --reload
```

## 提交通知任务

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
      "event_id": "evt_123",
      "event_type": "user_registered"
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

## 查询任务状态

```sh
curl http://127.0.0.1:8000/notifications/task_1 \
  -H 'X-Internal-Token: dev-token'
```

示例响应：

```json
{
  "task_id": "task_1",
  "status": "retrying",
  "attempt_count": 1,
  "max_attempts": 5,
  "last_error": "HTTP 500",
  "next_attempt_at": "2026-07-01T12:05:00"
}
```

## 查询投递尝试

```sh
curl http://127.0.0.1:8000/notifications/task_1/attempts \
  -H 'X-Internal-Token: dev-token'
```

示例响应：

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

## 查询 dead letter 任务

```sh
curl 'http://127.0.0.1:8000/notifications/dead-letter?limit=50' \
  -H 'X-Internal-Token: dev-token'
```

示例响应：

```json
{
  "items": [
    {
      "task_id": "task_1",
      "status": "dead_letter",
      "url": "https://vendor.example.com/callback",
      "method": "POST",
      "attempt_count": 5,
      "max_attempts": 5,
      "last_error": "HTTP 503",
      "updated_at": "2026-07-01T12:30:00"
    }
  ]
}
```

## 手动重试失败任务

仅 `failed` 和 `dead_letter` 任务允许人工重试。成功时返回 `202 Accepted`，并让任务回到 `retrying`。

人工重试保留历史 `attempt_count` 和原始 `last_error`。`max_attempts` 表示自动投递上限；人工重试是显式补偿动作，因此后续总尝试次数可能超过 `max_attempts`。

```sh
curl -X POST http://127.0.0.1:8000/notifications/task_1/retry \
  -H 'X-Internal-Token: dev-token'
```

示例响应：

```json
{
  "task_id": "task_1",
  "status": "retrying",
  "next_attempt_at": "2026-07-01T12:35:00"
}
```

如果任务不是 `failed` 或 `dead_letter`，接口返回 `409 Conflict`。

## 状态含义

| 状态 | 含义 |
| --- | --- |
| `pending` | 任务已保存，等待首次投递。 |
| `delivering` | worker 正在投递。 |
| `retrying` | 投递失败，等待下一次重试。 |
| `succeeded` | 投递成功，终态。 |
| `failed` | 不可重试失败，终态，可人工重试。 |
| `dead_letter` | 可重试失败达到最大尝试次数，终态，可人工重试。 |
