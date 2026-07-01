# AI 使用说明

本文档用于最终提交时说明 AI 在项目中的使用方式。它聚合关键结论，详细过程和决策记录拆分到子文档中维护。

## 文档导航

- [AI 协作过程](sessions.md)：按阶段记录 AI 参与了哪些分析、设计、文档和代码工作。
- [AI 建议与关键决策](decisions.md)：记录 AI 建议、是否采纳、开发者确认的决策及原因。

## AI 提供的帮助

- 从 PDF 作业说明中提取并整理了项目目标、提交要求、设计说明要求和评估重点。
- 帮助初始化项目文档结构，包括 README、AGENTS.md、作业要求整理、MVP 计划、演进方案和测试规范。
- 初步整理了第一版系统边界、可靠性语义、失败处理策略和可演进方向。
- 根据开发者要求补充了 DDD 与 Clean Architecture 混合架构文档。
- 根据开发者要求补充了 AI 开发流程规范，要求后续开发按“需求 -> spec -> 确认 -> plan -> TDD 实现”的顺序执行。
- 根据开发者要求补充了严格 TDD 规范和 pre-commit 质量门。
- 按照 TDD 初始化了 Python 项目骨架。
- 根据开发者要求改用 uv 管理 Python 和依赖，并通过 `uv.lock` 锁定完整依赖树。

## 当前关键结论

- 第一版优先做 MVP，而不是完整通知平台。
- 可靠性语义采用至少一次投递。
- 架构采用 DDD 与 Clean Architecture 混合方式。
- 代码开发必须严格遵守 TDD。
- Python 项目使用 uv 管理，默认命令通过 `uv run ...` 执行。
- 依赖版本通过 `pyproject.toml` 中的精确版本和 `uv.lock` 锁定。
- pre-commit 是本地最终质量门，必须包含 ruff、mypy、import-linter 和 pytest。

## 后续维护要求

每次重要需求、设计或代码修改后，应同步更新：

- [sessions.md](sessions.md)：记录 AI 在本轮提供了什么帮助。
- [decisions.md](decisions.md)：记录 AI 建议是否采纳，以及开发者做出的关键决策原因。
