# AI 使用说明

本文档用于最终提交时说明 AI 在项目中的使用方式。重点记录开发者如何主导需求、架构、范围、质量门和取舍，AI 作为执行与校验辅助参与实现。

## 文档导航

- [AI 协作过程](sessions.md)：按阶段记录 AI 参与了哪些分析、设计、文档和代码工作。
- [开发者工程决策与取舍](decisions.md)：记录开发者确认的关键工程决策、原因和后续边界。

## AI 参与方式

- 从 PDF 作业说明中提取并整理了项目目标、提交要求、设计说明要求和评估重点。
- 帮助初始化项目文档结构，包括 README、AGENTS.md、作业要求整理、MVP 计划、演进方案和测试规范。
- 初步整理了第一版系统边界、可靠性语义、失败处理策略和可演进方向。
- 根据开发者要求补充了 DDD 与 Clean Architecture 混合架构文档。
- 根据开发者要求补充了 AI 开发流程规范，要求后续开发按“需求 -> spec -> 确认 -> plan -> TDD 实现”的顺序执行。
- 根据开发者要求补充了严格 TDD 规范和 pre-commit 质量门。
- 按照 TDD 初始化了 Python 项目骨架。
- 根据开发者要求改用 uv 管理 Python 和依赖，并通过 `uv.lock` 锁定完整依赖树。
- 按照确认后的 spec 和 plan，实现了通知任务提交、状态查询、SQLite 持久化、外部 HTTP 投递、重试判定和可选进程内 worker。
- 按照开发者确认的 Phase 7 范围，实现投递尝试查询、dead letter 查询、手动重试、结构化日志、GitHub Actions CI 和 API 示例文档。
- 协助维护 README、架构文档、进度文档和交付验收清单，确保最终交付说明与代码能力一致。

## 当前关键结论

- 第一版优先做 MVP，而不是完整通知平台。
- 可靠性语义采用至少一次投递。
- 架构采用 DDD 与 Clean Architecture 混合方式。
- 代码开发必须严格遵守 TDD。
- Python 项目使用 uv 管理，默认命令通过 `uv run ...` 执行。
- 依赖版本通过 `pyproject.toml` 中的精确版本和 `uv.lock` 锁定。
- pre-commit 是本地最终质量门，必须包含 ruff、mypy、import-linter 和 pytest。
- 当前 MVP 已形成可靠投递闭环：提交任务、持久化、worker 扫描、HTTP 投递、重试或失败归档、stale delivering 恢复、状态查询、投递尝试查询、dead letter 查询和手动重试。
- 第一版不引入消息队列、分布式 worker 锁、管理后台、完整 metrics/tracing 或复杂供应商治理。

## 后续维护要求

每次重要需求、设计或代码修改后，应同步更新：

- [sessions.md](sessions.md)：记录 AI 在本轮提供了什么帮助。
- [decisions.md](decisions.md)：记录开发者做出的关键工程决策、取舍原因和后续边界。
