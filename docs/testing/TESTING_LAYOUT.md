# 测试目录规范

本项目计划使用 Python + pytest。测试文件集中放在 `tests/` 下，并按测试层级分目录。

## 推荐目录

```text
tests/
  unit/
    domain/
    application/
  integration/
    interfaces/
    infrastructure/
    worker/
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
  - `tests/unit/domain/test_notification_task.py`
  - `tests/unit/domain/test_retry_policy.py`
  - `tests/unit/application/test_submit_notification.py`
  - `tests/integration/interfaces/test_notifications_api.py`
  - `tests/integration/infrastructure/test_notification_repository.py`

## Fixtures 和 Factories

- 通用 fixture 放在 `tests/fixtures/` 或对应目录的 `conftest.py`。
- 对象构造 helpers 放在 `tests/factories/`。
- 测试 fake、fake clock、fake dispatcher 放在 `tests/support/`。
- 测试辅助代码不能被生产代码导入。

## 测试数据

- 测试数据应小而真实。
- 不使用生产数据、真实 token 或真实供应商 URL。
- 时间、随机数和外部响应必须可控。

## 断言原则

- 断言可观察行为，而不是内部实现细节。
- 领域测试断言状态变化和业务结果。
- API 测试断言 HTTP 状态码、响应字段和错误格式。
- repository 测试断言数据能被正确保存和读取。
