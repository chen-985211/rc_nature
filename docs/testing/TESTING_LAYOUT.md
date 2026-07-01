# 测试目录规范

本项目计划使用 Python + pytest。测试文件集中放在 `tests/` 下，先按测试层级分目录，再按 DDD 业务领域分组。

## 推荐目录

```text
tests/
  unit/
    notification/
    provider/
    delivery/
  integration/
    notification/
    provider/
    delivery/
  contract/
  e2e/
  fixtures/
  factories/
  support/
```

## 命名规范

- 测试文件使用 `test_*.py`。
- 测试函数使用 `test_should_*` 或 `test_<behavior>`。
- 文件名应表达被保护的行为，例如：
  - `tests/unit/notification/test_notification_task.py`
  - `tests/unit/notification/test_submit_notification.py`
  - `tests/unit/delivery/test_retry_policy.py`
  - `tests/integration/notification/test_notifications_api.py`
  - `tests/integration/notification/test_notification_repository.py`

## Fixtures 和 Factories

- 通用 fixture 放在 `tests/fixtures/` 或对应目录的 `conftest.py`。
- 对象构造 helpers 放在 `tests/factories/`。
- 测试 fake、fake clock、fake dispatcher 放在 `tests/support/`。
- 测试辅助代码不能被生产代码导入。

## DDD 测试组织规则

测试目录按业务领域组织，而不是按生产代码层组织。当前建议的领域分组：

- `notification`：通知任务创建、查询、幂等、状态。
- `delivery`：外部 HTTP 投递、重试、失败归档、dead letter。
- `provider`：供应商配置、认证、签名、限流。MVP 阶段可暂不创建。

测试层级表达“测试粒度”：

- `tests/unit/<domain>/`：领域内的规则、用例和小范围行为测试。
- `tests/integration/<domain>/`：领域内跨边界行为测试，例如 API、repository、worker 装配。
- `tests/contract/<domain>/`：领域对外契约测试，例如 HTTP 请求/响应 schema。
- `tests/e2e/<domain>/`：跨多个边界的端到端关键流程。

测试可以为了验证业务行为穿过多层代码，不要求测试目录复刻 Clean Architecture 分层。生产代码仍然遵守 Clean Architecture 依赖方向。

当测试需要 fake repository、fake dispatcher、fake clock 或 fake ID generator 时，优先放在 `tests/support/`。

## 测试数据

- 测试数据应小而真实。
- 不使用生产数据、真实 token 或真实供应商 URL。
- 时间、随机数和外部响应必须可控。

## 断言原则

- 断言可观察行为，而不是内部实现细节。
- 领域测试断言状态变化和业务结果。
- API 测试断言 HTTP 状态码、响应字段和错误格式。
- repository 测试断言数据能被正确保存和读取。
