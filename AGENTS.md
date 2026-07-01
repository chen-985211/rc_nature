# AGENTS.md

本文件用于引导 AI 编码助手理解本项目。开始任何代码或文档修改前，请先阅读本文件。

## 读取顺序

1. 先读 [README.md](README.md)，了解项目目标和当前状态。
2. 再读 [docs/assignment-requirements.md](docs/assignment-requirements.md)，确认作业原始要求。
3. 再读 [docs/development-process.md](docs/development-process.md)，严格遵守“需求 -> spec -> 确认 -> plan -> 代码”的开发流程。
4. 再读 [docs/process.md](docs/process.md)，确认当前完成状态和下一步规划。
5. 再读 [docs/technical-decisions.md](docs/technical-decisions.md)，确认技术栈、依赖管理和 MVP 默认值。
6. 再读 [docs/architecture.md](docs/architecture.md)，遵循 DDD 与 Clean Architecture 的分层和依赖方向。
7. 然后读 [docs/mvp-plan.md](docs/mvp-plan.md)，理解当前建议的 MVP 边界和取舍。
8. 如涉及架构扩展，再读 [docs/evolution-plan.md](docs/evolution-plan.md)，遵循分阶段演进路线。
9. 涉及代码行为时，阅读 [docs/testing/TESTING_STRATEGY.md](docs/testing/TESTING_STRATEGY.md)，并按测试矩阵和运行手册执行 TDD。
10. 修改完成后更新 [docs/ai-usage/](docs/ai-usage/)，记录 AI 参与了什么、没有采纳什么、哪些决策由人类确认。

## 项目目标

构建一个内部 API 通知服务。业务系统提交外部 HTTP(S) 通知任务后，本服务负责稳定、可靠地投递到目标地址。业务系统不需要同步关心外部 API 的返回值。

当前仓库名与当前项目文件夹名一致，都是 `rc_nature`。不要再把仓库名作为未决问题处理。

## 工作原则

- 开发过程必须遵循 [docs/development-process.md](docs/development-process.md)：开发者提出需求后，AI 先给 spec；spec 经开发者确认后，AI 再给 plan；最后根据 plan 实现代码。
- 代码开发必须严格遵守 TDD：先写失败测试，确认失败符合预期，再写最小实现让测试通过，最后在测试保护下重构。
- 每次 AI 修改代码后，必须运行 `uv run pre-commit run --all-files` 作为最终验证；如果无法运行，必须说明原因。
- 优先完成最小可行实现，不堆叠复杂平台能力。
- 所有重要设计都要能解释取舍原因。
- 明确系统边界：哪些问题解决，哪些问题暂不解决。
- 可靠性语义建议使用“至少一次投递”，不要宣称“恰好一次”。
- 投递前必须先持久化任务，避免进程崩溃导致请求丢失。
- 对网络错误、超时、HTTP 5xx、HTTP 429 等可恢复失败进行重试。
- 对长期失败的任务进入失败归档或 dead letter 状态，便于后续人工处理。
- 不要把供应商业务语义、复杂编排平台、可视化管理后台作为第一版必需功能。
- 架构采用 DDD 与 Clean Architecture 混合方式：领域层表达核心规则，应用层编排 use case，接口层处理协议转换，基础设施层实现数据库和外部 HTTP 等细节。
- 依赖方向必须指向内层：`domain` 不依赖外部框架，`application` 不导入 FastAPI、SQLAlchemy 或 httpx。

## Testing

本项目严格遵守 TDD 和项目测试规范。

对于行为变更、bug 修复、API 变更、持久化变更、worker 变更、可靠性逻辑变更：

- 先阅读 [docs/testing/TESTING_STRATEGY.md](docs/testing/TESTING_STRATEGY.md)。
- 使用 [docs/testing/TESTING_MATRIX.md](docs/testing/TESTING_MATRIX.md) 选择最低有意义的测试层。
- 按 [docs/testing/TESTING_LAYOUT.md](docs/testing/TESTING_LAYOUT.md) 放置测试文件。
- 满足 [docs/testing/TESTING_REQUIREMENTS.md](docs/testing/TESTING_REQUIREMENTS.md) 的最低要求。
- 按 [docs/testing/TESTING_RUNBOOK.md](docs/testing/TESTING_RUNBOOK.md) 运行相关测试。
- pre-commit 必须纳入测试，至少执行 `ruff`、`mypy` 和 `pytest`；MVP 阶段默认通过 `uv run pre-commit run --all-files` 运行全部本地质量检查。
- bug fix 必须先写回归测试，除非明确说明无法测试。
- 最终说明必须报告测试新增、测试运行、未运行测试和剩余风险。

## 文档要求

当修改设计或实现时，同步维护文档：

- README 中应保留项目概览、运行方式和测试方式。
- 设计文档中应回答系统边界、架构分层、失败处理、取舍与演进。
- AI 使用说明中应保留真实协作记录，不能只写空泛总结。

## 完成标准

一个可提交版本至少应包含：

- 可运行的 MVP 代码。
- 清晰的 API 使用方式。
- 至少覆盖核心可靠性路径的测试。
- README 或设计文档中的关键取舍说明。
- 完整的 AI 使用说明。
