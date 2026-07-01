# 测试策略与 TDD

本项目严格遵守 TDD。任何行为代码、业务规则、API、持久化、worker 或外部投递逻辑变更，都必须先写测试，再写实现。

## 目标

- 用测试保护可靠投递核心语义。
- 让领域规则可以脱离 FastAPI、SQLAlchemy、httpx 单独验证。
- 在最低有意义的测试层证明行为正确。
- 避免依赖真实外部供应商 API。
- 每次 bug 修复都留下回归测试。

## TDD 工作流

每个功能开发必须遵循 Red、Green、Refactor：

1. Red：先写一个能表达目标行为的失败测试。
2. 确认测试失败原因与预期一致。
3. Green：写最少实现让测试通过。
4. Refactor：在测试保护下整理代码结构。
5. 运行相关测试，确认仍然通过。

如果需求需要多个行为，拆成多个小测试逐步推进，不要一次写完大块实现。

## 测试层级

### Unit Tests

用于验证纯业务规则：

- `NotificationTask` 状态流转。
- `RetryPolicy` 对 HTTP 状态码、超时、网络错误的判断。
- 指数退避和 next_attempt_at 计算。
- 幂等键和任务创建规则。

单元测试目录按 DDD 业务领域组织，例如 `tests/unit/notification/` 和 `tests/unit/delivery/`。

### Application Behavior Tests

用于验证 use case 编排：

- 提交通知任务会先持久化并返回 task id。
- 查询任务状态返回正确 DTO。
- 投递失败会记录 attempt 并进入 retrying 或 dead_letter。

这些测试应使用 fake repository、fake dispatcher、fake clock，避免真实数据库和网络。

### Integration Tests

用于验证真实边界：

- FastAPI 路由、请求校验和响应结构。
- SQLAlchemy repository 与 SQLite 测试库。
- worker 扫描待投递任务并更新状态。

集成测试目录同样按 DDD 业务领域组织，例如 `tests/integration/notification/`。

### Contract Tests

用于锁定内部 API 约定：

- `POST /notifications` 的请求和响应字段。
- `GET /notifications/{task_id}` 的状态格式。
- 错误响应格式。

### End-to-End Tests

第一版不默认要求完整 E2E。只有当某条关键流程无法在 integration test 中证明时，才补充 E2E。

## 外部 HTTP 测试原则

- 不允许测试依赖真实第三方 API。
- 使用 fake dispatcher、httpx `MockTransport` 或本地测试服务模拟外部响应。
- 必须覆盖成功、超时、网络错误、HTTP 429、HTTP 5xx、不可重试 4xx。

## AI 贡献要求

AI 在实现代码时必须：

- 在 spec 中写清验收标准。
- 在 plan 中写清先添加哪些失败测试。
- 实现时先提交或展示失败测试，再写生产代码。
- 将测试纳入 pre-commit，确保本地质量门不只检查格式和 lint，也会运行 pytest。
- 每次代码修改完成后运行 `uv run pre-commit run --all-files`。
- 最终说明测试新增了什么、运行了什么、未运行什么、剩余风险是什么。
