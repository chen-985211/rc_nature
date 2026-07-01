# 测试矩阵

使用本矩阵为每类变更选择最低有意义的测试层。风险更高时应增加更高层测试。

| 变更类型 | 最低测试要求 | 风险更高时增加 |
| --- | --- | --- |
| 文档-only 变更 | 不需要代码测试 | 如有文档生成或链接校验，则运行对应检查 |
| 领域模型或领域规则 | unit test | application test 验证 use case 是否正确使用领域规则 |
| 重试策略、幂等、状态流转 | unit test 覆盖成功、失败、边界 | integration test 覆盖 worker 或 repository 行为 |
| use case 编排 | application test，使用 fake port | API integration test |
| HTTP API endpoint | integration test 覆盖路由、校验、响应 | contract test 锁定请求响应格式 |
| repository 或数据库模型 | integration test，使用 SQLite 测试库 | migration test 或性能检查 |
| worker、调度、后台任务 | unit test 覆盖决策逻辑，integration test 覆盖任务领取和状态更新 | 并发或失败恢复测试 |
| 外部 HTTP 投递 | unit test 使用 fake dispatcher 或 MockTransport | integration test 使用本地测试服务 |
| bug fix | 先写能复现问题的回归测试 | 如果问题逃过低层测试，补充 integration 或 contract test |
| 架构或目录调整 | 现有相关测试全部通过 | 增加 import boundary 或 smoke test |
| 依赖、构建或配置变更 | 安装、lint、测试、启动 smoke | CI 或打包验证 |

## 强制升级规则

以下情况不能只写 unit test：

- 行为依赖数据库持久化。
- 行为依赖 FastAPI 的请求校验或序列化。
- 行为依赖 worker 与 repository 的配合。
- 行为涉及重试、幂等、任务领取或并发。
- 行为会影响公开 API 约定。

## 不新增测试的例外

如果某次代码变更没有新增测试，最终说明必须写明：

- 为什么不新增测试。
- 运行了哪些现有测试或手工验证。
- 剩余风险。
- 后续如何让该行为可测试。
