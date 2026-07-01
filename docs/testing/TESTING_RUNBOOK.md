# 测试运行手册

本项目使用 uv 管理 Python、虚拟环境和依赖。依赖版本通过 `pyproject.toml` 中的精确版本和 `uv.lock` 锁定。

## 命令清单

| 目的 | 命令 | 说明 |
| --- | --- | --- |
| 安装依赖 | `uv sync --group dev` | 创建 `.venv` 并同步锁定依赖 |
| 安装 pre-commit hooks | `uv run pre-commit install` | 安装本地 Git hook |
| 运行 pre-commit 全量检查 | `uv run pre-commit run --all-files` | 最终本地质量门 |
| 运行全部测试 | `uv run pytest` | 默认测试入口 |
| 运行 unit tests | `uv run pytest tests/unit` | 快速 TDD 循环 |
| 运行 integration tests | `uv run pytest tests/integration` | 真实边界测试 |
| 运行 contract tests | `uv run pytest tests/contract` | API 约定测试 |
| 覆盖率 | `uv run pytest --cov=notification_service` | 覆盖率观察 |
| lint | `uv run ruff check .` | lint |
| format check | `uv run ruff format --check .` | 格式检查 |
| type check | `uv run mypy src` | 静态类型检查 |
| import boundary check | `uv run lint-imports` | Clean Architecture 依赖方向检查 |
| security scan | `uv run bandit -c pyproject.toml -r src` | Python 安全静态扫描 |
| dependency audit | `uv run pip-audit` | 依赖漏洞检查 |
| dependency usage check | `uv run deptry .` | 未使用依赖和缺失依赖检查 |

## Pre-commit 质量门

pre-commit 是本项目代码修改后的统一验证入口。`.pre-commit-config.yaml` 至少包含：

- `uv run ruff check .`
- `uv run ruff format --check .`
- `uv run mypy src`
- `uv run lint-imports`
- `uv run pytest`

MVP 阶段项目规模较小，pre-commit 默认运行全部 pytest 测试。后续如果测试套件变慢，可以把 pre-commit 中的测试调整为 unit tests，同时让 CI 运行完整测试，但必须在本文档中说明分层原因。

AI 每次修改代码后必须运行：

```sh
uv run pre-commit run --all-files
```

## TDD 本地循环

开发新行为时：

```sh
uv run pytest tests/unit/path/to/test_file.py
```

确认失败原因正确后，实现最小代码，再运行：

```sh
uv run pytest tests/unit/path/to/test_file.py
```

功能完成前运行相关层级：

```sh
uv run pytest tests/unit tests/integration
```

然后运行最终质量门：

```sh
uv run pre-commit run --all-files
```

## 当前注意事项

- 不允许测试访问真实第三方供应商 API。
- 外部 HTTP 行为使用 fake、mock transport 或本地测试服务。

## 最终汇报要求

每次实现代码后，最终说明必须包含：

- Tests added。
- Tests run。
- Tests not run。
- Pre-commit result。
- Residual risk。
