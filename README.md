# rc_nature

AI Coding 作业：API 通知系统设计与实现。

仓库名与当前项目文件夹名一致，均为 `rc_nature`。

本项目目标是设计并实现一个内部服务：业务系统把需要调用的外部 HTTP(S) 通知请求提交给本服务，本服务负责尽可能可靠地投递到目标供应商地址。

## 当前状态

项目已完成需求整理和文档初始化，代码实现尚未开始。

## 文档导航

- [作业要求整理](docs/assignment-requirements.md)：从 PDF 作业说明中提取的完整要求。
- [AI 开发流程规范](docs/development-process.md)：规定需求、spec、确认、plan、代码实现的协作顺序。
- [架构文档](docs/architecture.md)：DDD 与 Clean Architecture 混合架构、分层职责和目录结构。
- [MVP 计划](docs/mvp-plan.md)：第一版系统边界、可靠性策略和演进方向。
- [演进方案](docs/evolution-plan.md)：从 MVP 到队列化、多 worker、供应商治理和高可用的路线图。
- [测试策略与 TDD](docs/testing/TESTING_STRATEGY.md)：规定严格 TDD、测试层级和 AI 测试要求。
- [AI 使用说明](docs/ai-usage.md)：最终提交时需要补充的 AI 协作记录。
- [AGENTS.md](AGENTS.md)：给 AI 编码助手的项目工作指南。

## 交付物要求

最终 GitHub 仓库需要包含：

1. README 或设计文档：说明问题理解、整体架构、核心设计、关键工程决策与取舍。
2. 最小可行代码实现，也就是 MVP。
3. AI 使用说明：说明 AI 在哪些地方提供帮助、哪些建议没有采纳、哪些关键决策由开发者自己做出以及原因。

## 下一步建议

1. 确认技术栈。
2. 实现接收通知请求的 HTTP API。
3. 增加持久化、异步投递、重试和失败归档。
4. 补充测试与运行说明。
5. 持续更新 `docs/ai-usage.md`。
